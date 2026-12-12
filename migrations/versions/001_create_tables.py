"""Create the application tables and PostgreSQL enums."""

from alembic import op
import sqlalchemy as sa

revision = "001_create_tables"
down_revision = None

transaction_type = sa.Enum("INCOME", "EXPENSE", name="transactiontype")
category = sa.Enum(
    "FOOD",
    "TRANSPORT",
    "ENTERTAINMENT",
    "HEALTH",
    "EDUCATION",
    "SHOPPING",
    "BILLS",
    "SALARY",
    "FREELANCE",
    "INVESTMENT",
    "OTHER",
    name="transactioncategory",
)
goal_status = sa.Enum("ACTIVE", "COMPLETED", "PAUSED", "CANCELLED", name="goalstatus")


def timestamps():
    return (
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
    )


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("email", sa.String, nullable=False),
        sa.Column("username", sa.String, nullable=False),
        sa.Column("hashed_password", sa.String, nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        *timestamps(),
    )
    op.create_table(
        "transactions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("type", transaction_type, nullable=False),
        sa.Column("category", category, nullable=False),
        sa.Column("description", sa.String),
        sa.Column(
            "date",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        *timestamps(),
    )
    op.create_table(
        "goals",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, nullable=False),
        sa.Column("title", sa.String, nullable=False),
        sa.Column("description", sa.String),
        sa.Column("target_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column(
            "current_amount", sa.Numeric(14, 2), nullable=False, server_default="0"
        ),
        sa.Column("status", goal_status, nullable=False, server_default="ACTIVE"),
        sa.Column("target_date", sa.DateTime(timezone=True)),
        sa.Column("is_achieved", sa.Boolean, nullable=False, server_default=sa.false()),
        *timestamps(),
    )


def downgrade() -> None:
    for table in ("goals", "transactions", "users"):
        op.drop_table(table)
    for enum in (goal_status, category, transaction_type):
        enum.drop(op.get_bind())
