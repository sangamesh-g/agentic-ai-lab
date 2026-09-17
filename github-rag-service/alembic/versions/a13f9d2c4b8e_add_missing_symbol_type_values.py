"""add missing symbol type enum values

Revision ID: a13f9d2c4b8e
Revises: b4bc42c914bc
Create Date: 2026-09-17

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "a13f9d2c4b8e"
down_revision: Union[str, Sequence[str], None] = "b4bc42c914bc"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Bring existing PostgreSQL ``symboltype`` enums in line with SymbolType."""
    for value in (
        "GLOBAL_VARIABLE",
        "GLOBAL_CONSTANT",
        "CLASS_VARIABLE",
    ):
        op.execute(
            "ALTER TYPE symboltype ADD VALUE IF NOT EXISTS "
            f"'{value}'"
        )


def downgrade() -> None:
    # PostgreSQL does not support removing enum values directly.  Leaving the
    # additional labels is safe and avoids a destructive type/table rewrite.
    pass
