from datetime import datetime

from sqlalchemy import (
    String,
    Integer,
    DateTime,
    ForeignKey,
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
)

from db.base import Base
from enum import Enum


class SymbolType(str, Enum):
    MODULE = "MODULE"
    IMPORT = "IMPORT"

    GLOBAL_VARIABLE = "GLOBAL_VARIABLE"
    GLOBAL_CONSTANT = "GLOBAL_CONSTANT"

    CLASS = "CLASS"
    CLASS_VARIABLE = "CLASS_VARIABLE"

    FUNCTION = "FUNCTION"
    METHOD = "METHOD"

from sqlalchemy import Enum as SqlEnum

class Symbol(Base):

    __tablename__ = "symbols"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    repository_id: Mapped[int] = mapped_column(
        ForeignKey(
            "repositories.id",
            ondelete="CASCADE",
        ),
        index=True,
    )

    document_id: Mapped[int] = mapped_column(
        ForeignKey(
            "documents.id",
            ondelete="CASCADE",
        ),
        index=True,
    )

    chunk_id: Mapped[int] = mapped_column(
        ForeignKey(
            "chunks.id",
            ondelete="CASCADE"
        ),
        index=True,
    )

    name: Mapped[str] = mapped_column(
        String(255),
        index=True,
    )

    type: Mapped[SymbolType] = mapped_column(
        SqlEnum(SymbolType),
        index=True,
    )

    # qualified_name=UserService.login
    qualified_name: Mapped[str] = mapped_column(
        String(255),
        index=True,
    )

    start_line: Mapped[int] = mapped_column(
        Integer,
    )

    end_line: Mapped[int] = mapped_column(
        Integer,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now,
    )


'''
Chunks
=======
Large retrievable code blocks

Examples:
- module chunk
- class chunk
- method chunk
- function chunk
'''
'''
Symbols
========
Named entities

Examples:
- UserService
- UserService.login
- DATABASE_URL
- os
- create_user
'''