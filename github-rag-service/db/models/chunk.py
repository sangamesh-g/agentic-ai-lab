from datetime import datetime

from sqlalchemy import String
from sqlalchemy import Integer
from sqlalchemy import Text
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from db.base import Base
from enum import Enum
from sqlalchemy import Enum as SqlEnum
from sqlalchemy import Computed
from sqlalchemy.dialects.postgresql import TSVECTOR

class ChunkType(str, Enum):
    MODULE = "MODULE"# other than global,rest all
    CLASS = "CLASS"
    FUNCTION = "FUNCTION"
    METHOD = "METHOD"
    GLOBAL = "GLOBAL" #only for variables and constants


class Chunk(Base):

    __tablename__ = "chunks"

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

    chunk_index: Mapped[int] = mapped_column(
        Integer,
    )

    chunk_type: Mapped[ChunkType] = mapped_column(
        SqlEnum(ChunkType),
        index=True,
    )

    name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    # (parent)qualified_name=UserService
    qualified_name: Mapped[str | None] = mapped_column( # parent_symbol
        String(255),
        nullable=True,
    )

    start_line: Mapped[int] = mapped_column(
        Integer,
    )

    end_line: Mapped[int] = mapped_column(
        Integer,
    )

    content: Mapped[str] = mapped_column(
        Text,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now,
    )

    # english for removing stopwords,stemming
    # simple for exact match, faster unlike english
    search_vector = mapped_column(
        TSVECTOR,
        Computed(
            """
            setweight(
                to_tsvector('simple', coalesce(qualified_name, '')),
                'A'
            )
            ||
            setweight(
                to_tsvector('simple', coalesce(content, '')),
                'B'
            )
            """,
            persisted=True,
        ),
        nullable=False,
    )

'''
MODULE → imports, module docstring, __all__, etc.
GLOBAL → module-level assignments, FastAPI app, router, logger, settings, executable initialization.
CLASS → class definition, decorators, class variables, docstring.
FUNCTION → top-level functions.
METHOD → methods inside classes.
'''