from uuid import uuid4

from slugify import slugify

from langgraph.types import Command

from pipelines.coding.graph import build_graph
from pipelines.coding.nodes import CodingNodes
from pipelines.coding.state import CodingGraphState

from pipelines.coding.schemas import (
    PipelineStatus,
    RunCodingResponse,
    AgentStatusResponse,
    ReviewDecision,
)


class CodingPipeline:

    def __init__(
        self,
        nodes: CodingNodes,
        checkpointer,
    ):
        self.graph = build_graph(
            nodes,
            checkpointer,
        )

    def _config(
        self,
        thread_id: str,
    ):
        return {
            "configurable": {
                "thread_id": thread_id,
            }
        }

    async def run(
        self,
        *,
        goal: str,
        repository_id: int,
    ) -> RunCodingResponse:

        thread_id = str(uuid4())

        state: CodingGraphState = {

            "thread_id": thread_id,

            "goal": goal,

            "repository_id": repository_id,

            "status": PipelineStatus.RUNNING,

            "feature_branch":
                f"agent/{slugify(goal)}-{thread_id[:8]}",

            "retrieval_response": None,

            "context": None,

            "tasks": [],

            "history": [],

            "current_task": None,

            "planner_response": None,

            "coding_response": None,

            "execution_result": None,

            "git_result": None,

            "review_decision": None,

            "filesystem_requests": [],

            "file_errors": None,

            "retry_count": 0,

            "max_retries": 3,

            "last_failed_node": None,

            "last_error": None,

            "retryable_error": False,
        }

        result = await self.graph.ainvoke(
            state,
            config=self._config(thread_id),
        )

        #
        # Interrupted?
        #
        if "__interrupt__" in result:

            interrupt = result["__interrupt__"][0].value

            return RunCodingResponse(

                thread_id=thread_id,

                status=PipelineStatus.WAITING_FOR_REVIEW,

                message="Waiting for human review.",

                review=ReviewDecision.model_validate(
                    interrupt
                ),
            )

        return RunCodingResponse(

            thread_id=thread_id,

            status=PipelineStatus.COMPLETED,

            message="Pipeline completed.",

        )

    async def review(
        self,
        *,
        thread_id: str,
        decision: ReviewDecision,
    ) -> RunCodingResponse:

        result = await self.graph.ainvoke(

            Command(
                resume=decision.model_dump(),
            ),

            config=self._config(
                thread_id,
            ),

        )

        if "__interrupt__" in result:

            interrupt = result["__interrupt__"][0].value

            return RunCodingResponse(

                thread_id=thread_id,

                status=PipelineStatus.WAITING_FOR_REVIEW,

                message="Waiting for another review.",

                review=ReviewDecision.model_validate(
                    interrupt
                ),
            )

        return RunCodingResponse(

            thread_id=thread_id,

            status=PipelineStatus.COMPLETED,

            message="Pipeline completed.",

        )

    async def status(
        self,
        thread_id: str,
    ) -> AgentStatusResponse:

        snapshot = await self.graph.aget_state(
            self._config(thread_id),
        )

        values = snapshot.values

        current = values.get(
            "current_task",
        )

        return AgentStatusResponse(

            thread_id=thread_id,

            status=values.get(
                "status",
                PipelineStatus.RUNNING,
            ),

            current_task_id=(
                current.id
                if current
                else None
            ),

            current_task=(
                current.title
                if current
                else None
            ),

            latest_summary=(

                values["planner_response"].summary

                if values.get(
                    "planner_response"
                )

                else None

            ),

            review=values.get(
                "review_decision",
            ),

            execution=values.get(
                "execution_result",
            ),

            git=values.get(
                "git_result",
            ),

        )

    async def cancel(
        self,
        thread_id: str,
    ) -> AgentStatusResponse:

        snapshot = await self.graph.aget_state(
            self._config(thread_id),
        )

        values = snapshot.values

        values["status"] = PipelineStatus.CANCELLED

        await self.graph.aupdate_state(
            self._config(thread_id),
            values,
        )

        return await self.status(
            thread_id,
        )

    async def retry(
        self,
        *,
        thread_id: str,
    ) -> RunCodingResponse:

        result = await self.graph.ainvoke(

            Command(
                resume={
                    "retry": True,
                }
            ),

            config=self._config(thread_id),
        )

        if "__interrupt__" in result:

            payload = result["__interrupt__"][0].value

            return RunCodingResponse(

                thread_id=thread_id,

                status=PipelineStatus.WAITING_FOR_REVIEW,

                message="Pipeline paused.",

                review=ReviewDecision.model_validate(
                    payload
                ),
            )

        return RunCodingResponse(

            thread_id=thread_id,

            status=PipelineStatus.COMPLETED,

            message="Pipeline completed.",
        )