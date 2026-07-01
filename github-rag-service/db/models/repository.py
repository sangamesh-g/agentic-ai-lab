from datetime import datetime

from sqlalchemy import String
from sqlalchemy import DateTime

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from db.base import Base
from enum import Enum
from sqlalchemy import Enum as SqlEnum
from sqlalchemy import Text, Float



class RepositoryStatus(str, Enum):
    PENDING  = "PENDING"
    CLONING  = "CLONING"
    INDEXING = "INDEXING"
    READY    = "READY"
    FAILED   = "FAILED"

class Repository(Base):

    __tablename__ = "repositories"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    user_id: Mapped[str] = mapped_column(
        String(255),
        index=True,
    )

    repo_url: Mapped[str] = mapped_column(
        String(1000),
    )

    clone_path: Mapped[str | None] = mapped_column(
        String(1000),
        nullable=True,
    )

    latest_commit_sha: Mapped[str | None] = mapped_column(
        String(40),
        nullable=True,
    )

    document_count: Mapped[int] = mapped_column(
        server_default="0",
    )

    chunk_count : Mapped[int] = mapped_column(
        server_default="0",
    )

    symbol_count : Mapped[int] = mapped_column(
        server_default="0",
    )

    embedding_count : Mapped[int] = mapped_column(
        server_default="0",
    )
    
    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    indexed_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    status: Mapped[RepositoryStatus] = mapped_column(
        SqlEnum(RepositoryStatus),
        default=RepositoryStatus.PENDING.value,
    )

    processing_time_seconds: Mapped[float] = mapped_column(
        Float,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now,
        onupdate=datetime.now,
    )