from datetime import datetime

from sqlalchemy import String
from sqlalchemy import Integer
from sqlalchemy import Text
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from db.base import Base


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

    chunk_type: Mapped[str] = mapped_column(
        String(50),
    )

    symbol_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    # parent_qualified_name=UserService
    parent_qualified_name: Mapped[str | None] = mapped_column( # parent_symbol
        String(255),
        nullable=True,
    )

    start_line: Mapped[int] = mapped_column(
        Integer,
    )

    end_line: Mapped[int] = mapped_column(
        Integer,
    )

    #length of the chunk
    # token_count: Mapped[int] = mapped_column(
    #     Integer,
    #     default=0,
    # )

    content: Mapped[str] = mapped_column(
        Text,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now,
    )