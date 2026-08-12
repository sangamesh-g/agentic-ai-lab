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
    CodeInterruptResponse,
    PipelineInterruptAdapter,
)

from core.tracing.langgraph import (
    instrument_langgraph,  
)
from sqlalchemy.ext.asyncio import AsyncSession
from pipelines.coding.repository import CodingPipelineRepository

class CodingPipeline:

    def __init__(
        self,
        nodes: CodingNodes,
        checkpointer,
        db: AsyncSession,
    ):

        self.pipeline_repository = CodingPipelineRepository(db)

        graph = build_graph(
            nodes,
            checkpointer,
        )

        self.graph = instrument_langgraph(
            graph,
        )

    def _config(
        self,
        thread_id: str,
        *,
        repository_id: int | None = None,
        goal: str | None = None,
        clone_path: str | None = None,
    ):
        return {
            "configurable": {
                "thread_id": thread_id,
                "repository_id": repository_id,
            },
            "metadata": {
                "clone_path": clone_path,
                "workflow": "coding",
                "repository_id": repository_id,
                "goal": goal,
            },
            "tags": [
                "coding-pipeline",
                "agentic-workflow",
            ],
        }

    async def run(
        self,
        *,
        goal: str,
        repository_id: int,
        repo_url: str,
    ) -> RunCodingResponse:

        thread_id = str(uuid4())

        state: CodingGraphState = {

            "thread_id": thread_id,

            "goal": goal,

            "repository_id": repository_id,

            "repository_url": repo_url,

            "status": PipelineStatus.RUNNING,

            "feature_branch":
                f"agent/{slugify(goal)}-{thread_id[:8]}",

            "retrieval_response": None,

            "context": None,

            "tasks": [],

            "history": [],

            "planning_iteration": 1,

            "current_task": None,

            "planner_response": None,

            "coding_response": None,

            "execution_result": None,

            "git_result": None,

            "current_interrupt": None,

            "interrupt_response": None,

            "filesystem_requests": [],

            "file_errors": None,

            "retry_counts": {},

            "max_retries": 3,

            "last_failed_node": None,

            "last_error": None,

            "retryable_error": False,
        }

        result = await self.graph.ainvoke(
            state,
            config=self._config(
                thread_id,
                repository_id=repository_id,
                goal=goal,
                clone_path=repo_url,
            ),
        )

        #
        # Interrupted?
        #
        if "__interrupt__" in result:

            interrupt = result["__interrupt__"][0].value

            return RunCodingResponse(

                thread_id=thread_id,

                status=PipelineStatus.WAITING_FOR_INTERRUPT,

                message="Waiting for human review.",

                interrupt=PipelineInterruptAdapter.validate_python(
                    interrupt
                ),
            )

        return RunCodingResponse(

            thread_id=thread_id,

            status=PipelineStatus.COMPLETED,

            message="Pipeline completed.",

            interrupt=None

        )

    async def resume(
        self,
        *,
        thread_id: str,
        response: CodeInterruptResponse,
    ) -> RunCodingResponse:

        result = await self.graph.ainvoke(

            Command(
                resume=response.model_dump(),
            ),

            config=self._config(
                thread_id,
            ),

        )

        if "__interrupt__" in result:

            interrupt = result["__interrupt__"][0].value

            return RunCodingResponse(

                thread_id=thread_id,

                status=PipelineStatus.WAITING_FOR_INTERRUPT,

                message="Pipeline interrupted again.",

                interrupt=PipelineInterruptAdapter.validate_python(
                    interrupt
                ),
            )

        return RunCodingResponse(

            thread_id=thread_id,

            status=PipelineStatus.COMPLETED,

            message="Pipeline completed.",

            interrupt=None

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

            interrupt=values.get(
                "current_interrupt",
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
