"""Verify migrations on a new, disposable PostgreSQL instance."""

import asyncio
from contextlib import contextmanager
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile

import asyncpg

ROOT = Path(__file__).resolve().parents[1]
DEMO = "finhance_module5_test"


def pg_binary(name):
    if os.getenv("PG_BIN"):
        return Path(os.environ["PG_BIN"]) / name
    binary = shutil.which(name)
    if binary:
        return Path(binary)
    return Path(r"C:\Program Files\PostgreSQL\18\bin") / f"{name}.exe"


def run(*args, **kwargs):
    subprocess.run(args, cwd=ROOT, check=True, **kwargs)


async def check_empty(url):
    db = await asyncpg.connect(url)
    try:
        count = await db.fetchval(
            "SELECT count(*) FROM pg_tables WHERE schemaname = 'public'"
        )
        print(f"Tables before migration: {count}", flush=True)
        if count:
            raise RuntimeError("Expected an empty database")
    finally:
        await db.close()


async def verify(url):
    db = await asyncpg.connect(url)
    try:
        version = await db.fetchval("SELECT version_num FROM alembic_version")
        print("Revision:", version)
        if version != "005_expense_requests":
            raise RuntimeError("Unexpected revision")
        for table, expected in (
            ("users", 1),
            ("transactions", 2),
            ("goals", 1),
            ("api_requests", 0),
            ("expense_requests", 0),
            ("expense_events", 0),
        ):
            count = await db.fetchval(f"SELECT count(*) FROM {table}")
            print(f"{table}: {count} rows")
            if count != expected:
                raise RuntimeError(f"Unexpected row count in {table}")
        types = await db.fetch("""
            SELECT contype::text AS kind, count(*) AS total
            FROM pg_constraint
            WHERE conrelid IN ('users'::regclass, 'transactions'::regclass, 'goals'::regclass)
              AND contype IN ('p', 'f', 'c', 'u')
            GROUP BY contype
        """)
        counts = {row["kind"]: row["total"] for row in types}
        if counts != {"p": 3, "f": 2, "c": 7, "u": 2}:
            raise RuntimeError(f"Unexpected constraints: {counts}")
        print("Constraints: 3 PK, 2 FK, 7 CHECK, 2 UNIQUE")
        indexes = await db.fetch("""
            SELECT indexname, indexdef FROM pg_indexes
            WHERE schemaname = 'public' AND tablename IN ('users','transactions','goals')
            ORDER BY indexname
        """)
        for index in indexes:
            print(index["indexdef"])
        names = {index["indexname"] for index in indexes}
        if (
            len(names) != 7
            or not {"ix_transactions_user_date", "ix_goals_user_created_at"} <= names
        ):
            raise RuntimeError("Unexpected indexes")
    finally:
        await db.close()


@contextmanager
def temporary_postgres(folder, database):
    data = folder / "data"
    password = secrets.token_urlsafe(32)
    password_file = folder / "password"
    password_file.write_text(password, encoding="ascii")
    run(
        pg_binary("initdb"),
        "-D",
        data,
        "-U",
        "tester",
        "-A",
        "scram-sha-256",
        "--pwfile",
        password_file,
        "-E",
        "UTF8",
        "--locale=C",
        stdout=subprocess.DEVNULL,
    )
    password_file.unlink()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])

    run(
        pg_binary("pg_ctl"),
        "-D",
        data,
        "-l",
        folder / "postgres.log",
        "-o",
        f"-p {port} -h 127.0.0.1",
        "-w",
        "start",
    )
    try:
        run(
            pg_binary("createdb"),
            "-h",
            "127.0.0.1",
            "-p",
            port,
            "-U",
            "tester",
            database,
            env=dict(os.environ, PGPASSWORD=password),
        )
        yield dict(
            host="127.0.0.1",
            port=int(port),
            user="tester",
            password=password,
            database=database,
        )
    finally:
        run(pg_binary("pg_ctl"), "-D", data, "-m", "fast", "-w", "stop")


def demo(folder):
    with temporary_postgres(folder, DEMO) as db:
        port = db["port"]
        url = f"postgresql://tester:{db['password']}@127.0.0.1:{port}/{DEMO}"
        env = dict(
            os.environ, DATABASE_URL=url.replace("postgresql:", "postgresql+asyncpg:")
        )
        print(f"Empty database: {DEMO} on 127.0.0.1:{port}", flush=True)
        asyncio.run(check_empty(url))
        print("python -m alembic upgrade head", flush=True)
        run(sys.executable, "-m", "alembic", "upgrade", "head", env=env)
        print("Repeat upgrade and compare with SQLAlchemy models", flush=True)
        run(sys.executable, "-m", "alembic", "upgrade", "head", env=env)
        asyncio.run(verify(url))
        run(sys.executable, "-m", "alembic", "check", env=env)
        print("Migration checks passed", flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="finhance_migrations_") as folder:
        demo(Path(folder))
