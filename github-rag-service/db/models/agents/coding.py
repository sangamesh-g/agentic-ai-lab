from datetime import datetime
from enum import Enum

from sqlalchemy import (
    DateTime,
    Enum as SqlEnum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base


class CodingPipelineStatus(str, Enum):

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    WAITING_APPROVAL = "WAITING_APPROVAL"
    INTERRUPTED = "INTERRUPTED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class CodingPipeline(Base):

    __tablename__ = "coding_pipelines"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    #
    # LangGraph / workflow identity
    #
    thread_id: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
    )

    #
    # Repository being modified
    #
    repository_id: Mapped[int] = mapped_column(
        ForeignKey(
            "repositories.id",
            ondelete="CASCADE",
        ),
        index=True,
    )

    #
    # Runtime clone location
    #
    clone_path: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    #
    # User's requested goal
    #
    goal: Mapped[str] = mapped_column(
        Text,
    )

    #
    # Current workflow status
    #
    status: Mapped[CodingPipelineStatus] = mapped_column(
        SqlEnum(CodingPipelineStatus),
        index=True,
        default=CodingPipelineStatus.PENDING,
    )

    #
    # Current planner/coding task
    #
    current_task_id: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    #
    # Final answer / summary
    #
    answer: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    #
    # Last failure information
    #
    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    #
    # Timestamps
    #
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )