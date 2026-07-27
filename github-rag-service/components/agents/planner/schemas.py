from typing import Literal

from pydantic import BaseModel, Field

from components.context.schemas import RetrievedContext


class Task(BaseModel):

    id: int

    title: str

    description: str

    priority: int = 1

    status: Literal[
        "pending",
        "running",
        "completed",
        "failed",
    ] = "pending"

    files: list[str] = Field(
        default_factory=list,
    )

    symbols: list[str] = Field(
        default_factory=list,
    )

    depends_on: list[int] = Field(
        default_factory=list,
    )


class PlannerRequest(BaseModel):

    goal: str

    context: RetrievedContext

    tasks: list[Task] = Field(
        default_factory=list,
    )

    last_result: str | None = None


class PlannerResponse(BaseModel):

    summary: str

    tasks: list[Task]

    next_task_id: int | None

    completed: bool

    reason: str