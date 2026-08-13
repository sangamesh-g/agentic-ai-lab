from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import (
    CodingPipeline,
    CodingPipelineStatus,
)


class CodingPipelineRepository:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.db = db

    async def create(
        self,
        *,
        thread_id: str,
        repository_id: int,
        goal: str,
        clone_path: str | None = None,
    ) -> CodingPipeline:

        pipeline = CodingPipeline(
            thread_id=thread_id,
            repository_id=repository_id,
            goal=goal,
            clone_path=clone_path,
            status=CodingPipelineStatus.PENDING,
        )

        self.db.add(pipeline)

        await self.db.flush()

        return pipeline

    async def get_by_id(
        self,
        pipeline_id: int,
    ) -> CodingPipeline | None:

        result = await self.db.execute(
            select(CodingPipeline).where(
                CodingPipeline.id == pipeline_id
            )
        )

        return result.scalar_one_or_none()

    async def get_by_thread_id(
        self,
        thread_id: str,
    ) -> CodingPipeline | None:

        result = await self.db.execute(
            select(CodingPipeline).where(
                CodingPipeline.thread_id == thread_id
            )
        )

        return result.scalar_one_or_none()

    async def update_status(
        self,
        pipeline: CodingPipeline,
        status: CodingPipelineStatus,
    ) -> CodingPipeline:

        pipeline.status = status

        if status == CodingPipelineStatus.RUNNING:
            pipeline.started_at = datetime.now(timezone.utc)

        elif status in {
            CodingPipelineStatus.COMPLETED,
            CodingPipelineStatus.FAILED,
            CodingPipelineStatus.CANCELLED,
        }:
            pipeline.completed_at = datetime.now(timezone.utc)

        await self.db.flush()

        return pipeline

    async def update_clone_path(
        self,
        pipeline: CodingPipeline,
        clone_path: str,
    ) -> CodingPipeline:

        pipeline.clone_path = clone_path

        await self.db.flush()

        return pipeline

    async def update_task(
        self,
        pipeline: CodingPipeline,
        task_id: int | None,
    ) -> CodingPipeline:

        pipeline.current_task_id = task_id

        await self.db.flush()

        return pipeline

    async def complete(
        self,
        pipeline: CodingPipeline,
        *,
        answer: str,
    ) -> CodingPipeline:

        pipeline.status = (
            CodingPipelineStatus.COMPLETED
        )

        pipeline.answer = answer
        pipeline.error_message = None
        pipeline.completed_at = datetime.now(timezone.utc)

        await self.db.flush()

        return pipeline

    async def interrupt(
        self,
        pipeline: CodingPipeline,
        *,
        reason: str | None = None,
    ) -> CodingPipeline:

        pipeline.status = (
            CodingPipelineStatus.INTERRUPTED
        )

        if reason is not None:
            pipeline.error_message = reason

        await self.db.flush()

        return pipeline

    async def fail(
        self,
        pipeline: CodingPipeline,
        *,
        error_message: str,
    ) -> CodingPipeline:

        pipeline.status = (
            CodingPipelineStatus.FAILED
        )

        pipeline.error_message = error_message
        pipeline.completed_at = datetime.now(timezone.utc)

        await self.db.flush()

        return pipeline