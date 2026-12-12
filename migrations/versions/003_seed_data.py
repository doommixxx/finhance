"""Load reproducible fixtures only in the dedicated demonstration database."""

from alembic import op
import sqlalchemy as sa

revision = "003_seed_data"
down_revision = "002_add_constraints"


def upgrade() -> None:
    connection = op.get_bind()
    if (
        connection.scalar(sa.text("SELECT current_database()"))
        != "finhance_module5_test"
    ):
        return

    op.execute("""
        INSERT INTO users (email, username, hashed_password, is_active, created_at)
        VALUES ('demo@example.com', 'module5_demo', '!', false, '2026-11-01 09:00+07')
    """)
    op.execute("""
        INSERT INTO transactions (user_id, amount, type, category, date, created_at)
        SELECT id, 50000.00, 'INCOME', 'SALARY', '2026-11-02 09:00+07', '2026-11-02 09:00+07'
        FROM users WHERE username = 'module5_demo'
    """)
    op.execute("""
        INSERT INTO transactions (user_id, amount, type, category, date, created_at)
        SELECT id, 1450.50, 'EXPENSE', 'FOOD', '2026-11-03 14:00+07', '2026-11-03 14:00+07'
        FROM users WHERE username = 'module5_demo'
    """)
    op.execute("""
        INSERT INTO goals (user_id, title, target_amount, current_amount, created_at)
        SELECT id, 'Резерв', 30000.00, 5000.00, '2026-11-04 10:00+07'
        FROM users WHERE username = 'module5_demo'
    """)


def downgrade() -> None:
    if (
        op.get_bind().scalar(sa.text("SELECT current_database()"))
        == "finhance_module5_test"
    ):
        raise RuntimeError(
            "Use a fresh demo database to avoid deleting modified records"
        )
