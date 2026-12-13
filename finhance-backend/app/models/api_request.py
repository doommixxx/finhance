"""Metadata for the idempotency records written by app.api.common.once."""

from sqlalchemy import JSON, Column, ForeignKey, Integer, String, Table, Text

from app.core.database import Base

api_requests = Table(
    "api_requests",
    Base.metadata,
    Column(
        "user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    ),
    Column("path", Text, primary_key=True),
    Column("key", String(128), primary_key=True),
    Column("fingerprint", String(64), nullable=False),
    Column("response", JSON, nullable=False),
)
