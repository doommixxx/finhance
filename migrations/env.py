"""Run Alembic with the same async PostgreSQL connection settings as FastAPI."""

import asyncio
import logging

from alembic import context
from sqlalchemy import Connection

from app.core.database import Base, engine
from app.models import goal, transaction, user  # noqa: F401 — register ORM tables

logging.basicConfig(format="%(levelname)s %(message)s")
logging.getLogger("alembic").setLevel(logging.INFO)


def migrate(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run() -> None:
    try:
        async with engine.connect() as connection:
            await connection.run_sync(migrate)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    raise RuntimeError("Finhance migrations require a live PostgreSQL connection")

asyncio.run(run())
