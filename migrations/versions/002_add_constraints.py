"""Enforce ownership, unique identities and monetary invariants."""

from alembic import op

revision = "002_add_constraints"
down_revision = "001_create_tables"

checks = {
    "users": {
        "email_present": "email ~ '[^[:space:]]'",
        "username_present": "username ~ '[^[:space:]]'",
        "hash_present": "hashed_password ~ '[^[:space:]]'",
    },
    "transactions": {"amount": "amount > 0 AND amount <> 'NaN'"},
    "goals": {
        "title_present": "title ~ '[^[:space:]]'",
        "target_amount": "target_amount > 0 AND target_amount <> 'NaN'",
        "current_amount": "current_amount >= 0 AND current_amount <> 'NaN'",
    },
}

ordering = {"transactions": "date", "goals": "created_at"}


def upgrade() -> None:
    for column in ("email", "username"):
        op.create_unique_constraint(f"uq_users_{column}", "users", [column])
    for table, rules in checks.items():
        for name, condition in rules.items():
            op.create_check_constraint(f"ck_{table}_{name}", table, condition)
    for table, column in ordering.items():
        op.create_foreign_key(
            f"fk_{table}_user", table, "users", ["user_id"], ["id"], ondelete="RESTRICT"
        )
        op.create_index(f"ix_{table}_user_{column}", table, ["user_id", column])


def downgrade() -> None:
    for table, column in ordering.items():
        op.drop_index(f"ix_{table}_user_{column}", table_name=table)
        op.drop_constraint(f"fk_{table}_user", table, type_="foreignkey")
    for table, rules in checks.items():
        for name in rules:
            op.drop_constraint(f"ck_{table}_{name}", table, type_="check")
    for column in ("email", "username"):
        op.drop_constraint(f"uq_users_{column}", "users", type_="unique")
