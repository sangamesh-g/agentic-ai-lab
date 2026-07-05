"""update chunks and symbols models

Revision ID: 5dcf0e68a14b
Revises: 7bed4ebe714d
Create Date: 2026-07-05 10:49:34.276328

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '5dcf0e68a14b'
down_revision: Union[str, Sequence[str], None] = '7bed4ebe714d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()

    chunk_enum = sa.Enum(
        "MODULE",
        "CLASS",
        "FUNCTION",
        "METHOD",
        "GLOBAL",
        name="chunktype",
    )

    symbol_enum = sa.Enum(
        "MODULE",
        "IMPORT",
        "GLOBAL_VARIABLE",
        "GLOBAL_CONSTANT",
        "CLASS",
        "CLASS_VARIABLE",
        "FUNCTION",
        "METHOD",
        name="symboltype",
    )

    chunk_enum.create(bind, checkfirst=True)
    symbol_enum.create(bind, checkfirst=True)

    # -------------------- chunks --------------------

    op.add_column("chunks", sa.Column("name", sa.String(255), nullable=True))
    op.add_column("chunks", sa.Column("qualified_name", sa.String(255), nullable=True))

    op.execute("""
        ALTER TABLE chunks
        ALTER COLUMN chunk_type
        TYPE chunktype
        USING chunk_type::chunktype
    """)

    op.create_index(
        op.f("ix_chunks_chunk_type"),
        "chunks",
        ["chunk_type"],
        unique=False,
    )

    op.drop_column("chunks", "symbol_name")
    op.drop_column("chunks", "parent_qualified_name")

    # -------------------- symbols --------------------

    op.add_column("symbols", sa.Column("name", sa.String(255), nullable=False))
    op.add_column(
        "symbols",
        sa.Column(
            "type",
            symbol_enum,
            nullable=False,
        ),
    )

    op.alter_column(
        "symbols",
        "qualified_name",
        existing_type=sa.VARCHAR(length=500),
        type_=sa.String(length=255),
        existing_nullable=False,
    )

    op.execute("DROP INDEX IF EXISTS ix_symbols_symbol_name")
    op.execute("DROP INDEX IF EXISTS ix_symbols_symbol_type")

    op.create_index(
        op.f("ix_symbols_name"),
        "symbols",
        ["name"],
        unique=False,
    )

    op.create_index(
        op.f("ix_symbols_type"),
        "symbols",
        ["type"],
        unique=False,
    )

    op.drop_column("symbols", "symbol_name")
    op.drop_column("symbols", "parent_qualified_name")
    op.drop_column("symbols", "signature")


def downgrade() -> None:
    op.add_column(
        "symbols",
        sa.Column(
            "signature",
            sa.VARCHAR(length=500),
            nullable=True,
        ),
    )

    op.add_column(
        "symbols",
        sa.Column(
            "parent_qualified_name",
            sa.VARCHAR(length=255),
            nullable=True,
        ),
    )

    op.add_column(
        "symbols",
        sa.Column(
            "symbol_name",
            sa.VARCHAR(length=255),
            nullable=False,
        ),
    )

    op.drop_index(op.f("ix_symbols_type"), table_name="symbols")
    op.drop_index(op.f("ix_symbols_name"), table_name="symbols")

    op.alter_column(
        "symbols",
        "qualified_name",
        existing_type=sa.String(length=255),
        type_=sa.VARCHAR(length=500),
        existing_nullable=False,
    )

    op.drop_column("symbols", "type")
    op.drop_column("symbols", "name")

    op.add_column(
        "chunks",
        sa.Column(
            "parent_qualified_name",
            sa.VARCHAR(length=255),
            nullable=True,
        ),
    )

    op.add_column(
        "chunks",
        sa.Column(
            "symbol_name",
            sa.VARCHAR(length=255),
            nullable=True,
        ),
    )

    op.drop_index(op.f("ix_chunks_chunk_type"), table_name="chunks")

    op.alter_column(
        "chunks",
        "chunk_type",
        existing_type=sa.Enum(
            "MODULE",
            "CLASS",
            "FUNCTION",
            "METHOD",
            "GLOBAL",
            name="chunktype",
        ),
        type_=sa.VARCHAR(length=50),
        existing_nullable=False,
    )

    op.drop_column("chunks", "qualified_name")
    op.drop_column("chunks", "name")