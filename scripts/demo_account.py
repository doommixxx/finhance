"""Run a local production build against disposable data, never the configured DB."""

import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time

from check_migrations import ROOT, temporary_postgres

FRONT = "http://127.0.0.1:3107"


def serve(db):
    env = dict(
        os.environ,
        DATABASE_URL=f"postgresql+asyncpg://tester:{db['password']}@127.0.0.1:{db['port']}/finhance_ui",
        SECRET_KEY=secrets.token_urlsafe(36),
        ALLOWED_ORIGINS=json.dumps([FRONT]),
        FINHANCE_API_URL="http://127.0.0.1:8107/api/v1",
        BACKEND_PORT="8107",
        PYTHONIOENCODING="utf-8",
    )
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        env=env,
        cwd=ROOT,
        check=True,
    )
    children = []
    try:
        children.append(
            subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8107",
                ],
                cwd=ROOT / "finhance-backend",
                env=env,
            )
        )
        children.append(
            subprocess.Popen(
                [
                    "node",
                    "node_modules/next/dist/bin/next",
                    "start",
                    "-H",
                    "127.0.0.1",
                    "-p",
                    "3107",
                ],
                cwd=ROOT,
                env=env,
            )
        )
        print(f"Temporary account demo: {FRONT}/account (Ctrl+C to stop)", flush=True)
        while all(child.poll() is None for child in children):
            time.sleep(0.5)
        raise RuntimeError("Demo server stopped unexpectedly")
    except KeyboardInterrupt:
        pass
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
            child.wait()


if __name__ == "__main__":
    for port in (3107, 8107):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", port))
    with tempfile.TemporaryDirectory(prefix="finhance_account_") as folder:
        with temporary_postgres(Path(folder), "finhance_ui") as db:
            serve(db)
