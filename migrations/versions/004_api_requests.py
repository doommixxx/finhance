"""Store successful POST responses in the business transaction."""

from alembic import op
import sqlalchemy as sa

revision = "004_api_requests"
down_revision = "003_seed_data"


def upgrade():
    op.create_table(
        "api_requests",
        sa.Column(
            "user_id",
            sa.Integer,
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("path", sa.Text, primary_key=True),
        sa.Column("key", sa.String(128), primary_key=True),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("response", sa.JSON, nullable=False),
    )


def downgrade():
    op.drop_table("api_requests")
