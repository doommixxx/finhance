"""Local PostgreSQL backups for the small Finhance database on Windows."""

import argparse
import asyncio
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
import tempfile
from datetime import datetime, timedelta
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import unquote, urlsplit

import asyncpg
from cryptography.fernet import Fernet
from dotenv import dotenv_values

from check_migrations import ROOT, pg_binary, temporary_postgres

HOME = Path(os.environ["LOCALAPPDATA"]) / "Finhance"
KEY = HOME / "backup.key"
STORE = HOME / "backups"
CLOUD = HOME / "cloud.txt"
STAMP = "%Y%m%d-%H%M%S-%f"


def settings():
    url = urlsplit(dotenv_values(ROOT / "finhance-backend/.env")["DATABASE_URL"])
    if url.hostname not in ("localhost", "127.0.0.1", "::1"):
        raise ValueError("This utility supports local PostgreSQL only")
    return dict(
        host=url.hostname,
        port=url.port or 5432,
        user=unquote(url.username),
        password=unquote(url.password),
        database=unquote(url.path[1:]),
    )


def pg(db, tool, *args, data=None):
    env = dict(
        os.environ,
        PGHOST=db["host"],
        PGPORT=str(db["port"]),
        PGUSER=db["user"],
        PGPASSWORD=db["password"],
        PGDATABASE=db["database"],
        PGCLIENTENCODING="UTF8",
    )
    result = subprocess.run(
        [pg_binary(tool), "-w", *args], input=data, capture_output=True, env=env
    )
    if result.returncode:
        # COPY errors can include the entire failing row.
        raise RuntimeError(f"{tool} failed ({result.returncode}) for {db['database']}")
    return result.stdout


def delta(base, current):
    old, new = base.splitlines(keepends=True), current.splitlines(keepends=True)
    parts = []
    for tag, i, j, a, b in SequenceMatcher(
        None, old, new, autojunk=False
    ).get_opcodes():
        if tag == "equal":
            parts.append([i, j])
        elif tag != "delete":
            parts.append("".join(new[a:b]))
    return parts


def decode(path):
    raw = Fernet(KEY.read_bytes()).decrypt(path.read_bytes())
    return json.loads(gzip.decompress(raw))


def unpack(path):
    record = decode(path)
    if "base" in record:
        name = record["base"]
        if not re.fullmatch(r"[\d-]+-full.fhb", name):
            raise ValueError("Invalid base filename")
        base = unpack(path.with_name(name)).splitlines(keepends=True)
        sql = "".join(
            p if isinstance(p, str) else "".join(base[slice(*p)])
            for p in record["parts"]
        )
    else:
        sql = record["sql"]
    if hashlib.sha256(sql.encode()).hexdigest() != record["sha256"]:
        raise ValueError("Dump checksum mismatch")
    return sql


def save(db, mode):
    STORE.mkdir(parents=True, exist_ok=True)
    if not KEY.exists():
        if any(STORE.glob("*.fhb")):
            raise RuntimeError("Restore backup.key before continuing")
        with KEY.open("xb") as file:
            file.write(Fernet.generate_key())
    now = datetime.now()
    bases = sorted(STORE.glob("*-full.fhb"))
    base = bases[-1] if bases else None
    if mode == "auto":
        monday = now.date() - timedelta(days=now.weekday())
        mode = (
            "full"
            if not base or datetime.strptime(base.name[:8], "%Y%m%d").date() < monday
            else "diff"
        )
    if mode == "diff" and not base:
        raise RuntimeError("Create a full backup first")
    sql = pg(db, "pg_dump", "--no-owner", "--no-privileges").decode()
    record = {"sha256": hashlib.sha256(sql.encode()).hexdigest()}
    if mode == "diff":
        record.update(base=base.name, parts=delta(unpack(base), sql))
    else:
        record.update(sql=sql)
    path = STORE / f"{now.strftime(STAMP)}-{mode}.fhb"
    payload = gzip.compress(json.dumps(record, ensure_ascii=False).encode())
    temp = path.with_suffix(".tmp")
    temp.write_bytes(Fernet(KEY.read_bytes()).encrypt(payload))
    if unpack(temp) != sql:
        raise RuntimeError("Round trip failed")
    temp.replace(path)
    print(f"{db['database']}: {path.name}, {path.stat().st_size} bytes, checksum OK")
    if CLOUD.exists():
        folder = Path(CLOUD.read_text(encoding="utf-8-sig").strip())
        if (
            not folder.is_absolute()
            or not folder.is_dir()
            or folder.resolve() == STORE.resolve()
        ):
            raise ValueError("Check cloud.txt")
        for item in [base, path] if mode == "diff" else [path]:
            shutil.copyfile(item, folder / item.name)
        print("Encrypted files copied to sync folder; verify remote sync separately")
    else:
        print("Local only: cloud.txt not configured")


async def snapshot(db):
    connection = await asyncpg.connect(**db)
    try:
        await connection.execute("SET TIME ZONE 'UTC'")
        rows = await connection.fetch(
            "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1"
        )
        result = {}
        for row in rows:
            name = row["tablename"]
            quoted = '"' + name.replace('"', '""') + '"'
            values = await connection.fetch(
                f'SELECT to_jsonb(t)::text FROM public.{quoted} t ORDER BY to_jsonb(t)::text COLLATE "C"'
            )
            result[name] = (
                len(values),
                hashlib.sha256(json.dumps([v[0] for v in values]).encode()).digest(),
            )
        return result
    finally:
        await connection.close()


def schema(db):
    ddl = pg(db, "pg_dump", "--schema-only", "--no-owner", "--no-privileges")
    return [
        line
        for line in ddl.splitlines()
        if not line.startswith((b"\\restrict ", b"\\unrestrict "))
    ]


def restore(db, path, target, verify):
    start = time.monotonic()
    sql = unpack(path)
    print("Archive:", path.name, "SHA-256 OK")
    if (
        pg(
            target,
            "psql",
            "-X",
            "-At",
            "-c",
            "SELECT count(*) FROM pg_tables WHERE schemaname NOT IN ('pg_catalog','information_schema')",
        ).strip()
        != b"0"
    ):
        raise ValueError("Restore requires an empty database")
    print("New empty database:", target["database"])
    pg(
        target,
        "psql",
        "-X",
        "-q",
        "--set=ON_ERROR_STOP=1",
        "--single-transaction",
        "-f",
        "-",
        data=sql.encode(),
    )
    print(f"Restore completed in {time.monotonic() - start:.2f} s")
    if not verify:
        return
    if schema(db) != schema(target):
        raise RuntimeError("Schema mismatch")
    print("Schema, types, constraints and indexes: OK")
    before = asyncio.run(snapshot(db))
    after = asyncio.run(snapshot(target))
    if not before or before.keys() != after.keys():
        raise RuntimeError("Table list mismatch")
    for name, (count, digest) in before.items():
        if (count, digest) != after[name]:
            raise RuntimeError(f"Data mismatch in {name}")
        print(f"{name}: {count} / {after[name][0]} rows, contents OK")
    print(
        f"Verification passed. Total including checks: {time.monotonic() - start:.2f} s"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["full", "diff", "auto", "verify", "restore"])
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    if args.mode in ("verify", "restore"):
        archive = args.archive or max(STORE.glob("*.fhb"), default=None)
        if not archive:
            parser.error("No archives found")
        db = settings()
        if args.mode == "verify":
            with tempfile.TemporaryDirectory(prefix="finhance_check_") as folder:
                with temporary_postgres(
                    Path(folder), "finhance_restore_test"
                ) as target:
                    restore(db, archive, target, True)
        else:
            if db["database"] == "finhance_restore":
                parser.error("Restore target matches the source")
            restore(db, archive, dict(db, database="finhance_restore"), False)
    else:
        save(settings(), args.mode)
