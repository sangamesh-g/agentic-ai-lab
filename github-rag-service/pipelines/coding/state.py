from typing import TypedDict

from components.agents.coding.schemas import (
    CodingResponse,
    FileSystemRequest,
)
from components.agents.executor.schemas import (
    ExecutionResult,
    FailedOperations,
)
from components.agents.planner.schemas import (
    ImplementationTask,
    PlannerResponse,
    PlanningIteration,
)
from components.context.schemas import RetrievedContext
from components.github.schemas import (
    GitExecutionResult,
)
from components.retrieval.schemas import RetrievalResponse
from pipelines.coding.schemas import (
    CodeInterruptResponse,
    PipelineInterrupt,
    PipelineStatus,
)


class CodingGraphState(TypedDict):
    #
    # User Request
    #
    thread_id: str

    goal: str

    repository_id: int

    repository_url: str

    status: PipelineStatus

    #
    # Git Branch
    #
    feature_branch: str

    #
    # Latest retrieval output
    #
    retrieval_response: RetrievalResponse | None

    #
    # Repository Context
    #
    context: RetrievedContext  # add

    #
    # Planner Memory
    #
    tasks: list[ImplementationTask]  # add

    history: list[PlanningIteration]  # add

    planning_iteration: int

    #
    # Current task
    #
    current_task: ImplementationTask | None

    #
    # Latest planner output
    #
    planner_response: PlannerResponse | None

    #
    # Latest coding output
    #
    coding_response: CodingResponse | None

    #
    # Latest executor output
    #
    execution_result: ExecutionResult | None

    #
    # Git
    #
    git_result: GitExecutionResult | None

    #
    # Interrupts
    #

    current_interrupt: PipelineInterrupt | None

    interrupt_response: CodeInterruptResponse | None

    #
    # Every generated patch
    #
    filesystem_requests: list[FileSystemRequest]  # add

    file_errors: list[FailedOperations] | None  # add

    #
    # Retry
    #
    retry_counts: dict[str, int]

    max_retries: int

    last_failed_node: str | None

    last_error: str | None

    retryable_error: bool
