from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base

class RepositoryTree(Base):
    __tablename__ = "repository_trees"

    id: Mapped[int] = mapped_column(
        primary_key=True,
    )

    repository_id: Mapped[int] = mapped_column(
        ForeignKey("repositories.id",ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )

    clone_path: Mapped[str] = mapped_column(
        Text,
        unique=True,
        nullable=False,
    )

    tree_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now,
        onupdate=datetime.now,
        nullable=False,
    )