import logging
from uuid import uuid4

from slugify import slugify
from langgraph.types import Command
from sqlalchemy.ext.asyncio import AsyncSession

from pipelines.coding.graph import build_graph
from pipelines.coding.nodes import CodingNodes
from pipelines.coding.state import CodingGraphState
from pipelines.coding.repository import CodingPipelineRepository

from pipelines.coding.schemas import (
    PipelineStatus,
    RunCodingResponse,
    AgentStatusResponse,
    CodeInterruptResponse,
    PipelineInterruptAdapter,
)

from core.tracing.langgraph import instrument_langgraph


logger = logging.getLogger(__name__)


class CodingPipeline:

    def __init__(
        self,
        nodes: CodingNodes,
        checkpointer,
        db: AsyncSession,
    ):
        self.db = db

        self.pipeline_repository = (
            CodingPipelineRepository(db)
        )

        graph = build_graph(
            nodes,
            checkpointer,
        )

        self.graph = instrument_langgraph(
            graph,
        )

    # ------------------------------------------------------------------
    # LangGraph configuration
    # ------------------------------------------------------------------

    @staticmethod
    def _config(
        thread_id: str,
        *,
        repository_id: int | None = None,
        goal: str | None = None,
        clone_path: str | None = None,
    ) -> dict:

        return {
            "configurable": {
                "thread_id": thread_id,

                # Useful for nodes/checkpointer/runtime configuration.
                "repository_id": repository_id,
            },

            "metadata": {
                "workflow": "coding",
                "repository_id": repository_id,
                "goal": goal,
                "clone_path": clone_path,
            },

            "tags": [
                "coding-pipeline",
                "agentic-workflow",
            ],
        }

    # ------------------------------------------------------------------
    # Run
    # ------------------------------------------------------------------

    async def run(
        self,
        *,
        goal: str,
        repository_id: int,
        repo_url: str,
    ) -> RunCodingResponse:

        thread_id = str(uuid4())

        #
        # --------------------------------------------------------------
        # Create persistent pipeline record
        # --------------------------------------------------------------
        #

        pipeline = await (
            self.pipeline_repository.create(
                thread_id=thread_id,
                repository_id=repository_id,
                goal=goal,
            )
        )

        await self.pipeline_repository.update_status(
            pipeline,
            pipeline.status.RUNNING,
        )

        await self.db.commit()

        #
        # --------------------------------------------------------------
        # Initial graph state
        # --------------------------------------------------------------
        #

        graph_state: CodingGraphState = {

            "thread_id": thread_id,

            "goal": goal,

            "repository_id": repository_id,

            "repository_url": repo_url,

            "status": PipelineStatus.RUNNING,

            "feature_branch": (
                f"agent/"
                f"{slugify(goal)}-"
                f"{thread_id[:8]}"
            ),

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

        try:

            result = await self.graph.ainvoke(
                graph_state,
                config=self._config(
                    thread_id,
                    repository_id=repository_id,
                    goal=goal,
                ),
            )

        except Exception as exc:

            logger.exception(
                "Coding pipeline failed "
                "thread_id=%s repository_id=%s",
                thread_id,
                repository_id,
            )

            #
            # Persist failure.
            #
            await self.pipeline_repository.fail(
                pipeline,
                error_message=str(exc),
            )

            await self.db.commit()

            raise

        #
        # --------------------------------------------------------------
        # Human interruption
        # --------------------------------------------------------------
        #

        if "__interrupt__" in result:

            interrupt = (
                result["__interrupt__"][0].value
            )

            await self.pipeline_repository.update_status(
                pipeline,
                pipeline.status.WAITING_APPROVAL,
            )

            await self.db.commit()

            return RunCodingResponse(

                thread_id=thread_id,

                status=(
                    PipelineStatus.WAITING_FOR_INTERRUPT
                ),

                message="Waiting for human review.",

                interrupt=(
                    PipelineInterruptAdapter
                    .validate_python(interrupt)
                ),
            )

        #
        # --------------------------------------------------------------
        # Completed
        # --------------------------------------------------------------
        #

        #
        # Prefer the actual final answer from graph state
        # if your graph produces one.
        #
        answer = self._extract_answer(
            result,
        )

        await self.pipeline_repository.complete(
            pipeline,
            answer=answer,
        )

        await self.db.commit()

        return RunCodingResponse(

            thread_id=thread_id,

            status=PipelineStatus.COMPLETED,

            message="Pipeline completed.",

            interrupt=None,
        )

    # ------------------------------------------------------------------
    # Resume
    # ------------------------------------------------------------------

    async def resume(
        self,
        *,
        thread_id: str,
        response: CodeInterruptResponse,
    ) -> RunCodingResponse:

        #
        # --------------------------------------------------------------
        # Load persistent pipeline metadata
        # --------------------------------------------------------------
        #

        pipeline = await (
            self.pipeline_repository.get_by_thread_id(
                thread_id,
            )
        )

        if pipeline is None:

            raise ValueError(
                f"Coding pipeline not found: "
                f"{thread_id}"
            )

        #
        # Don't allow resume of terminal pipelines.
        #
        if pipeline.status in {
            pipeline.status.COMPLETED,
            pipeline.status.CANCELLED,
        }:

            raise ValueError(
                f"Pipeline cannot be resumed "
                f"from status {pipeline.status.value}"
            )

        #
        # --------------------------------------------------------------
        # Resume graph
        # --------------------------------------------------------------
        #

        try:

            result = await self.graph.ainvoke(

                Command(
                    resume=response.model_dump(),
                ),

                config=self._config(
                    thread_id,
                    repository_id=(
                        pipeline.repository_id
                    ),
                    goal=pipeline.goal,
                    clone_path=pipeline.clone_path,
                ),
            )

        except Exception as exc:

            logger.exception(
                "Coding pipeline resume failed "
                "thread_id=%s",
                thread_id,
            )

            await self.pipeline_repository.fail(
                pipeline,
                error_message=str(exc),
            )

            await self.db.commit()

            raise

        #
        # --------------------------------------------------------------
        # Interrupted again
        # --------------------------------------------------------------
        #

        if "__interrupt__" in result:

            interrupt = (
                result["__interrupt__"][0].value
            )

            await self.pipeline_repository.update_status(
                pipeline,
                pipeline.status.WAITING_APPROVAL,
            )

            await self.db.commit()

            return RunCodingResponse(

                thread_id=thread_id,

                status=(
                    PipelineStatus.WAITING_FOR_INTERRUPT
                ),

                message="Pipeline interrupted again.",

                interrupt=(
                    PipelineInterruptAdapter
                    .validate_python(interrupt)
                ),
            )

        #
        # --------------------------------------------------------------
        # Completed
        # --------------------------------------------------------------
        #

        answer = self._extract_answer(
            result,
        )

        await self.pipeline_repository.complete(
            pipeline,
            answer=answer,
        )

        await self.db.commit()

        return RunCodingResponse(

            thread_id=thread_id,

            status=PipelineStatus.COMPLETED,

            message="Pipeline completed.",

            interrupt=None,
        )

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------

    async def status(
        self,
        thread_id: str,
    ) -> AgentStatusResponse:

        #
        # DB is the source of pipeline metadata/status.
        #
        pipeline = await (
            self.pipeline_repository.get_by_thread_id(
                thread_id,
            )
        )

        if pipeline is None:

            raise ValueError(
                f"Coding pipeline not found: "
                f"{thread_id}"
            )

        #
        # LangGraph is the source of current execution state.
        #
        snapshot = await self.graph.aget_state(
            self._config(
                thread_id,
                repository_id=(
                    pipeline.repository_id
                ),
                goal=pipeline.goal,
                clone_path=pipeline.clone_path,
            ),
        )

        values = snapshot.values

        current = values.get(
            "current_task",
        )

        planner_response = values.get(
            "planner_response",
        )

        return AgentStatusResponse(

            thread_id=thread_id,

            status=values.get(
                "status",
                pipeline.status,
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
                planner_response.summary
                if planner_response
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

    # ------------------------------------------------------------------
    # Cancel
    # ------------------------------------------------------------------

    async def cancel(
        self,
        thread_id: str,
    ) -> AgentStatusResponse:

        pipeline = await (
            self.pipeline_repository.get_by_thread_id(
                thread_id,
            )
        )

        if pipeline is None:

            raise ValueError(
                f"Coding pipeline not found: "
                f"{thread_id}"
            )

        #
        # Don't mutate the complete graph state.
        #
        # Only update the field that actually changed.
        #
        await self.graph.aupdate_state(

            self._config(
                thread_id,
                repository_id=(
                    pipeline.repository_id
                ),
                goal=pipeline.goal,
                clone_path=pipeline.clone_path,
            ),

            {
                "status": PipelineStatus.CANCELLED,
            },
        )

        await self.pipeline_repository.update_status(
            pipeline,
            pipeline.status.CANCELLED,
        )

        await self.db.commit()

        return await self.status(
            thread_id,
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _extract_answer(
        result: dict,
    ) -> str:

        #
        # Adapt this once your CodingGraphState
        # gets a dedicated final answer field.
        #

        answer = result.get(
            "answer",
        )

        if isinstance(answer, str):
            return answer

        #
        # Some workflows may put the final answer
        # inside coding_response.
        #

        coding_response = result.get(
            "coding_response",
        )

        if coding_response is not None:

            if hasattr(
                coding_response,
                "answer",
            ):

                return (
                    coding_response.answer
                    or ""
                )

            if isinstance(
                coding_response,
                dict,
            ):

                value = coding_response.get(
                    "answer",
                )

                if isinstance(value, str):
                    return value

        return ""