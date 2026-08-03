from enum import Enum

from pydantic import BaseModel, Field

from components.agents.coding.schemas import (
    FileSystemRequest,
)

from components.agents.executor.schemas import (
    ExecutionResult,
)

from components.agents.planner.schemas import (
    ImplementationTask,
)

from components.github.schemas import (
    GitExecutionResult,
)


# ==========================================================
# Pipeline Status
# ==========================================================

class PipelineStatus(str, Enum):

    RUNNING = "running"

    WAITING_FOR_REVIEW = "waiting_for_review"

    COMPLETED = "completed"

    FAILED = "failed"

    CANCELLED = "cancelled"


# ==========================================================
# Human Review
# ==========================================================

class ReviewDecision(BaseModel):

    approved: bool

    comment: str | None = None

    filesystem_request: FileSystemRequest | None = None


# ==========================================================
# Requests
# ==========================================================

class RunCodingRequest(BaseModel):

    repository_id: int

    goal: str


class ReviewRequest(BaseModel):

    approved: bool

    comment: str | None = None

    filesystem_request: FileSystemRequest | None = None


# ==========================================================
# Responses
# ==========================================================

class RunCodingResponse(BaseModel):

    thread_id: str

    status: PipelineStatus

    message: str

    review: ReviewDecision | None = None



class AgentStatusResponse(BaseModel):

    thread_id: str

    status: PipelineStatus

    current_task_id: int | None = None

    current_task: str | None = None

    latest_summary: str | None = None

    review: ReviewDecision | None = None

    execution: ExecutionResult | None = None

    git: GitExecutionResult | None = None

