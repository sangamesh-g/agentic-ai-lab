from components.retrieval.service import RetrievalService
from components.retrieval.schemas import RetrievalRequest

from components.agents.coding.agent import CodingAgent
from components.agents.coding.schemas import CodingRequest

from components.agents.executor.service import ExecutorService

from components.agents.planner.agent import PlannerAgent
from components.agents.planner.schemas import (
    PlannerRequest,
    PlanningIteration,
)

from components.github.service import GitExecutionService
from components.github.schemas import GitExecutionRequest

from pipelines.coding.schemas import (
    PipelineStatus,
    ReviewInterrupt,
    RetryInterrupt,
    CodeInterruptResponse,
)

from pipelines.coding.state import CodingGraphState
from langgraph.types import interrupt

from pipelines.coding.retry import (
    is_retryable,
)
import logging

logger = logging.getLogger(__name__)


class CodingNodes:

    def __init__(
        self,
        retrieval: RetrievalService,
        planner: PlannerAgent,
        coding: CodingAgent,
        executor: ExecutorService,
        git: GitExecutionService,
    ):
        self.retrieval = retrieval
        self.planner = planner
        self.coding = coding
        self.executor = executor
        self.git = git

    async def retrieval_node(
        self,
        state: CodingGraphState,
    ):

        retrieval = await self._execute_node(

            state=state,

            node_name="retrieval",

            operation=lambda: self.retrieval.retrieve(

                RetrievalRequest(

                    query=state["goal"],

                    repository_id=state["repository_id"],

                    top_k=10,

                )

            ),

        )

        state["status"] = PipelineStatus.RUNNING

        state["context"] = retrieval.context

        state["retrieval_response"] = retrieval

        return state
        

    async def planner_node(
        self,
        state: CodingGraphState,
    ):

        response = await self._execute_node(

            state=state,

            node_name="planner",

            operation=lambda: self.planner.run(

                PlannerRequest(

                    goal=state["goal"],

                    context=state["context"],

                    tasks=state["tasks"],

                    history=state["history"],

                )

            ),

        )

        state["planner_response"] = response

        state["tasks"] = response.tasks

        if response.next_task_id is None:

            state["current_task"] = None

            return state

        state["current_task"] = next(

            (

                task

                for task in response.tasks

                if task.id == response.next_task_id

            ),

            None,

        )

        return state


    async def coding_node(
        self,
        state: CodingGraphState,
    ):

        response = await self._execute_node(

            state=state,

            node_name="coding",

            operation=lambda: self.coding.run(

                CodingRequest(

                    goal=state["goal"],

                    task=state["current_task"],

                    context=state["context"],

                    history=state["history"],

                )

            ),

        )

        state["coding_response"] = response

        return state


    async def approval_node(
        self,
        state: CodingGraphState,
    ):

        state["status"] = PipelineStatus.WAITING_FOR_INTERRUPT

        payload = ReviewInterrupt(

            title="Review generated patch",

            message=(
                "Review the generated filesystem "
                "operations before execution."
            ),

            task=state["current_task"],

            summary=state["coding_response"].summary,

            filesystem_request=(
                state["coding_response"].filesystem_request
            ),
        )

        state["current_interrupt"] = payload

        response = CodeInterruptResponse.model_validate(

            interrupt(
                payload.model_dump()
            )

        )

        state["interrupt_response"] = response

        if not response.approved:

            raise RuntimeError(
                response.comment
                or "Human rejected the generated changes."
            )

        reviewed_request = (

            response.filesystem_request

            if response.filesystem_request is not None

            else state["coding_response"].filesystem_request

        )

        state["coding_response"].filesystem_request = (
            reviewed_request
        )

        state["filesystem_requests"].append(
            reviewed_request,
        )

        state["current_interrupt"] = None

        state["interrupt_response"] = None

        state["status"] = PipelineStatus.RUNNING

        return state


    async def executor_node(
        self,
        state: CodingGraphState,
    ):

        result = await self._execute_node(

            state=state,

            node_name="executor",

            operation=lambda: self.executor.execute(
                state["coding_response"].filesystem_request,
                repository_id=state["repository_id"],

            ),

        )

        state["execution_result"] = result

        state["file_errors"] = result.errors

        return state


    async def git_node(
        self,
        state: CodingGraphState,
    ):

        result = await self._execute_node(

            state=state,

            node_name="git",

            operation=lambda: self.git.execute(

                GitExecutionRequest(

                    repository_url=state["repostory_url"],

                    branch=state["feature_branch"],

                    commit_message=f"{state['goal']}: {state['current_task'].title}",

                )

            ),

        )

        state["git_result"] = result

        state["history"].append(

            PlanningIteration(

                iteration=state["planning_iteration"],

                planner_summary=state[
                    "planner_response"
                ].summary,

                selected_task_id=state[
                    "current_task"
                ].id,

                execution_result=state[
                    "execution_result"
                ],

                tasks=state["tasks"],

            )

        )

        state["planning_iteration"] += 1

        return state


    async def _execute_node(
        self,
        *,
        state: CodingGraphState,
        node_name: str,
        operation,
    ):

        while True:

            retries = state["retry_counts"].get(
                node_name,
                0,
            )

            try:

                result = operation()

                if hasattr(
                    result,
                    "__await__",
                ):
                    result = await result

                #
                # Reset failure state.
                #
                state["retry_counts"][node_name] = 0

                state["last_failed_node"] = None

                state["last_error"] = None

                state["retryable_error"] = False

                state["current_interrupt"] = None

                state["interrupt_response"] = None

                return result

            except Exception as exc:

                retries += 1

                state["retry_counts"][node_name] = retries

                state["last_failed_node"] = node_name

                state["last_error"] = str(exc)

                retryable = is_retryable(exc)
                state["retryable_error"] = retryable

                logger.exception(
                    "%s node failed (attempt=%d).",
                    node_name,
                    retries,
                )

                #
                # Automatic retry.
                #
                if (
                    retryable
                    and retries <= state["max_retries"]
                ):

                    logger.warning(
                        "%s retry %d/%d",
                        node_name,
                        retries,
                        state["max_retries"],
                    )

                    continue

                #
                # Human intervention.
                #
                state["status"] = (
                    PipelineStatus.WAITING_FOR_INTERRUPT
                )

                payload = RetryInterrupt(

                    title="Execution failed",

                    message=(
                        f"{node_name} failed after "
                        f"{retries} attempt(s)."
                    ),

                    node=node_name,

                    error=str(exc),

                    retryable=retryable,

                    retry_count=retries,

                    max_retries=state["max_retries"],
                )

                state["current_interrupt"] = payload

                response = CodeInterruptResponse.model_validate(

                    interrupt(
                        payload.model_dump(),
                    )

                )

                state["interrupt_response"] = response

                if not response.approved:

                    state["status"] = (
                        PipelineStatus.CANCELLED
                    )

                    state["current_interrupt"] = None

                    state["interrupt_response"] = None

                    raise InterruptedError(

                        response.comment
                        or "Retry rejected."

                    )

                logger.info(
                    "%s retry approved by human.",
                    node_name,
                )

                state["status"] = (
                    PipelineStatus.RUNNING
                )

                state["current_interrupt"] = None

                state["interrupt_response"] = None

                #
                # Loop retries the node again.
                #
                continue
