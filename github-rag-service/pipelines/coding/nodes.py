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

from pipelines.coding.schemas import ReviewDecision
from pipelines.coding.state import CodingGraphState
from components.utils.context import merge_contexts
from langgraph.types import interrupt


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

        #
        # Initial repository retrieval.
        #
        # Gives the planner enough context to
        # decompose the user's goal.
        #

        retrieval = await self.retrieval.retrieve(

            RetrievalRequest(

                query=state["goal"],

                repository_id=state["repository_id"],

                top_k=10,

            )

        )

        state["context"] = retrieval.context
        state["retrival_response"] = retrieval

        return state
    

    async def planner_node(
        self,
        state: CodingGraphState,
    ):

        response = await self.planner.run(

            PlannerRequest(

                goal=state["goal"],

                context=state["context"],

                tasks=state["tasks"],

                history=state["history"],

            )

        )

        state["planner_response"] = response

        state["tasks"] = response.tasks

        state["completed"] = response.completed

        if response.next_task_id is None:

            state["current_task"] = None

            return state

        state["current_task"] = next(

            task

            for task in response.tasks

            if task.id == response.next_task_id

        )

        return state

    async def coding_node(
        self,
        state: CodingGraphState,
    ):

        response = await self.coding.run(

            CodingRequest(

                goal=state["goal"],

                task=state["current_task"],

                context=state["context"],

                history=state["history"],

            )

        )

        state["coding_response"] = response

        return state

    async def approval_node(
        self,
        state: CodingGraphState,
    ):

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

        #
        # Review object
        #
        state["approval"] = review

        #
        # Optional reviewer comment
        #
        state["comment"] = review.get(
            "comment",
        )

        #
        # Human may have edited the filesystem request.
        #
        reviewed_request = review.get(
            "filesystem_request",
            state["coding_response"].filesystem_request,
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

        result = await self.executor.execute(

            state["coding_response"].filesystem_request

        )

        state["execution_result"] = result

        state["file_errors"] = result.errors

        return state

    async def git_node(
        self,
        state: CodingGraphState,
    ):

        result = self.git.execute(

            GitExecutionRequest(

                branch="agent/" + str(

                    state["current_task"].id

                ),

                commit_message=state["current_task"].title,

            )

        )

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