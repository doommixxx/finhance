"""Expense approvals and transactional notification outbox."""

from alembic import op
import sqlalchemy as sa

revision = "005_expense_requests"
down_revision = "004_api_requests"


def upgrade():
    op.create_table(
        "expense_requests",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "author_id",
            sa.Integer,
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "reviewer_id",
            sa.Integer,
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint("author_id <> reviewer_id"),
        sa.CheckConstraint("amount > 0 AND amount <> 'NaN'"),
        sa.CheckConstraint("status IN ('pending','approved','rejected')"),
    )
    op.create_table(
        "expense_events",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "request_id",
            sa.Integer,
            sa.ForeignKey("expense_requests.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("delivered", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.UniqueConstraint("request_id", "status"),
    )


def downgrade():
    op.drop_table("expense_events")
    op.drop_table("expense_requests")
