from enum import Enum

from pydantic import BaseModel, TypeAdapter
from typing import Literal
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

    WAITING_FOR_INTERRUPT = "waiting_for_interrupt"

    COMPLETED = "completed"

    FAILED = "failed"

    CANCELLED = "cancelled"


# ==========================================================
# Requests
# ==========================================================

class RunCodingRequest(BaseModel):

    repository_id: int

    goal: str


# ==========================================================
# Interrupts
# ==========================================================

class InterruptType(str, Enum):

    REVIEW = "review"

    RETRY = "retry"

    TOOL_PERMISSION = "tool_permission"

    ERROR = "error"


class InterruptPayload(BaseModel):

    type: InterruptType

    title: str

    message: str


# for review coding response
class ReviewInterrupt(InterruptPayload):

    type: Literal[
        InterruptType.REVIEW
    ] = InterruptType.REVIEW

    task: ImplementationTask

    summary: str

    filesystem_request: FileSystemRequest


class RetryInterrupt(InterruptPayload):

    type: Literal[
        InterruptType.RETRY
    ] = InterruptType.RETRY

    node: str

    error: str

    retryable: bool

    retry_count: int

    max_retries: int

class ToolPermissionInterrupt(
    InterruptPayload,
):

    type: Literal[
        InterruptType.TOOL_PERMISSION
    ] = InterruptType.TOOL_PERMISSION

    tool: str

    arguments: dict


class ErrorInterrupt(
    InterruptPayload,
):

    type: Literal[
        InterruptType.ERROR
    ] = InterruptType.ERROR

    node: str

    traceback: str | None

# A variable of this type can hold one of several different interrupt objects.
PipelineInterrupt = (
    ReviewInterrupt
    | RetryInterrupt
    | ToolPermissionInterrupt
    | ErrorInterrupt
)

PipelineInterruptAdapter = TypeAdapter(
    PipelineInterrupt
)


# Human Response
class CodeInterruptResponse(BaseModel):

    approved: bool

    comment: str | None = None

    filesystem_request: (
        FileSystemRequest
        | None
    ) = None


class ReviewRequest(BaseModel):

    thread_id: str

    approved: bool

    comment: str | None = None

    filesystem_request: FileSystemRequest | None = None


# ==========================================================
# Responses
# ==========================================================

class RunCodingResponse(

    BaseModel,

):

    thread_id: str

    status: PipelineStatus

    message: str

    interrupt: (
        PipelineInterrupt
        | None
    ) = None


class AgentStatusResponse(BaseModel):

    thread_id: str

    status: PipelineStatus

    current_task_id: int | None = None

    current_task: str | None = None

    latest_summary: str | None = None

    interrupt: PipelineInterrupt | None

    execution: ExecutionResult | None = None

    git: GitExecutionResult | None = None

# =======================================================================================================
# Pipeline Details Response
# =======================================================================================================

from datetime import datetime
from db.models import CodingPipelineStatus

class CodingPipelineDetailsResponse(BaseModel):

    id: int

    thread_id: str

    repository_id: int

    clone_path: str | None

    goal: str

    status: CodingPipelineStatus

    current_task_id: int | None

    answer: str | None

    error_message: str | None

    created_at: datetime
    updated_at: datetime

    started_at: datetime | None
    completed_at: datetime | None