import asyncio

from worker.celery_app import celery_app

from db.session import AsyncSessionLocal

from db.models.ingestion.repository import RepositoryStatus

from domain.repositories.repository import (
    RepositoryRepository,
)

from domain.ingestion.service import (
    IngestionService,
)


async def _ingest_repository(
    repository_id: int,
) -> None:

    async with AsyncSessionLocal() as db:

        repository_repository = RepositoryRepository(db)

        repository = await repository_repository.get_by_id(
            repository_id
        )

        if not repository:
            return

        if repository.status == RepositoryStatus.READY:
            return

        ingestion_service = IngestionService(
            repository_repository
        )

        await ingestion_service.clone_repository(
            repository
        )


async def _mark_repository_failed(
    repository_id: int,
    error_message: str,
) -> None:

    async with AsyncSessionLocal() as db:

        repository_repository = RepositoryRepository(db)

        repository = await repository_repository.get_by_id(
            repository_id
        )

        if not repository:
            return

        repository.status = RepositoryStatus.FAILED
        repository.error_message = error_message

        await repository_repository.save(repository)


@celery_app.task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=3,
)
def ingest_repository_task(
    self,
    repository_id: int,
):

    try:

        asyncio.run(
            _ingest_repository(
                repository_id
            )
        )

    except Exception as exc:

        if self.request.retries >= self.max_retries:

            asyncio.run(
                _mark_repository_failed(
                    repository_id,
                    str(exc),
                )
            )

        raise
