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

from pipelines.coding.schemas import ReviewDecision,PipelineStatus
from pipelines.coding.state import CodingGraphState
from langgraph.types import interrupt

from pipelines.coding.retry import (
    is_retryable,
)
import logging

logger = logging.getLogger(__name__)



class RetryNode:
    pass


RETRY = RetryNode()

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

        if retrieval is RETRY:

            return state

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

        if response is RETRY:

            return state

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

        if response is RETRY:

            return state

        state["coding_response"] = response

        return state

    async def approval_node(
        self,
        state: CodingGraphState,
    ):

        state["status"] = PipelineStatus.WAITING_FOR_REVIEW

        review =  ReviewDecision.model_validate(

            interrupt(

                {

                    "task": state["current_task"],

                    "summary": state[
                        "coding_response"
                    ].summary,

                    "filesystem_request": state[
                        "coding_response"
                    ].filesystem_request,

                }

            )

        )

        state["status"] = PipelineStatus.RUNNING

        #
        # Review object
        #
        state["review_decision"] = review

        #
        # Human may have edited the filesystem request.
        #
        reviewed_request = (

            review.filesystem_request

            if review.filesystem_request is not None

            else state["coding_response"].filesystem_request

        )

        #
        # Replace request used by executor.
        #
        state[
            "coding_response"
        ].filesystem_request = reviewed_request

        #
        # Keep history of every approved request.
        #
        state[
            "filesystem_requests"
        ].append(
            reviewed_request,
        )

        return state

    async def executor_node(
        self,
        state: CodingGraphState,
    ):

        result = await self._execute_node(

            state=state,

            node_name="executor",

            operation=lambda: self.executor.execute(

                state["coding_response"].filesystem_request

            ),

        )

        if result is RETRY:

            return state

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

                    branch=state["feature_branch"],

                    commit_message=state["current_task"].title,

                )

            ),

        )

        if result is RETRY:

            return state

        state["git_result"] = result

        state["history"].append(

            PlanningIteration(

                iteration=len(
                    state["history"]
                ) + 1,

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

        return state

    async def _execute_node(
        self,
        *,
        state: CodingGraphState,
        node_name: str,
        operation,
    ):
        try:

            result = await operation()

            state["retry_counts"][node_name] = 0

            state["last_failed_node"] = None
            state["last_error"] = None
            state["retryable_error"] = False

            return result

        except Exception as exc:

            logger.exception(
                "%s node failed.",
                node_name,
            )

            state["last_failed_node"] = node_name
            state["last_error"] = str(exc)

            retryable = is_retryable(exc)

            state["retryable_error"] = retryable

            retry_count = (
                state["retry_counts"].get(
                    node_name,
                    0,
                )
                + 1
            )

            state["retry_counts"][node_name] = retry_count

            if (
                retryable
                and retry_count <= state["max_retries"]
            ):

                logger.warning(
                    "%s retry %d/%d",
                    node_name,
                    retry_count,
                    state["max_retries"],
                )

                return RETRY

            state["status"] = (
                PipelineStatus.WAITING_FOR_REVIEW
            )

            interrupt(
                {
                    "type": "retry",

                    "node": node_name,

                    "retryable": retryable,

                    "retry_count": retry_count,

                    "max_retries": state["max_retries"],

                    "error": str(exc),
                }
            )

            return RETRY