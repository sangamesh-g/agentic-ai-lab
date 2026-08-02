from typing import Literal

from pydantic import BaseModel, Field

from components.context.schemas import RetrievedContext


class ImplementationTask(BaseModel):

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

    qualified_names: list[str] = Field(
        default_factory=list,
    )


class TaskExecutionResult(BaseModel):
    """
    Result of the previously executed task.
    """

    task_id: int

    status: Literal[
        "completed",
        "failed",
    ]

    error_message: str | None = None

    summary: str

    modified_files: list[str] = Field(
        default_factory=list,
    )

    created_files: list[str] = Field(
        default_factory=list,
    )

    deleted_files: list[str] = Field(
        default_factory=list,
    )


class PlanningIteration(BaseModel):

    iteration: int

    planner_summary: str

    selected_task_id: int |None

    execution_result: TaskExecutionResult | None = None

    tasks: list[ImplementationTask] = Field(
        default_factory=list,
    )


class PlannerRequest(BaseModel):

    goal: str

    context: RetrievedContext

    tasks: list[ImplementationTask] = Field(
        default_factory=list,
    )

    history: list[PlanningIteration] = Field(
        default_factory=list,
    )


class PlannerResponse(BaseModel):

    summary: str

    tasks: list[ImplementationTask]

    next_task_id: int | None

    completed: bool

    reason: str

    # required_context: list[str] = Field(
    #     default_factory=list,
    # )