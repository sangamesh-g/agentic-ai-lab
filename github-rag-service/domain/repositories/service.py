from fastapi import HTTPException, status
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Repository, RepositoryStatus
from domain.embeddings.service import EmbeddingService
from domain.github.service import GitService
from domain.ingestion.service import IngestionService
from domain.repositories.repository import (
    RepositoryRepository,
)
from domain.synchronization.service import SynchronizationService


class RepositoryService:
    def __init__(
        self,
        db: AsyncSession,
        qdrant: QdrantClient,
        embedding_model: SentenceTransformer,
    ):

        self.repository_repository = RepositoryRepository(db)

        self.ingestion_service = IngestionService(db, qdrant, embedding_model)

        self.synchronization_service = SynchronizationService(
            db, qdrant, embedding_model
        )

        self.git_service = GitService()

        self.embedding_service = EmbeddingService(db, qdrant, embedding_model)

    async def _get_user_repository(
        self,
        repository_id: int,
        user_id: str,
    ) -> Repository:

        repository = await self.repository_repository.get_by_id(repository_id)

        if not repository:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Repository not found.",
            )

        if repository.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied.",
            )

        return repository

    async def create_repository(
        self,
        user_id: str,
        repo_url: str,
    ) -> Repository:

        repository = await self.repository_repository.get_by_user_and_repo_url(
            user_id=user_id,
            repo_url=repo_url,
        )

        if repository:
            if repository.status == RepositoryStatus.READY:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Repository already exists.",
                )

            if repository.status in (
                RepositoryStatus.CLONING,
                RepositoryStatus.INDEXING,
            ):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"Repository is currently {repository.status.value.lower()}."
                    ),
                )

            #
            # FAILED / PENDING
            # Reuse existing repository record.
            #

            await self.repository_repository.delete_documents(
                repository_id=repository.id
            )

            await self.embedding_service.delete_repository_embeddings(
                repository_id=repository.id
            )

            return await self.ingestion_service.clone_repository(
                repository,
            )

        clone_path = self.git_service.clone_path(
            user_id=user_id,
            repo_url=repo_url,
        )

        repository = Repository(
            user_id=user_id,
            repo_url=repo_url,
            clone_path=clone_path,
            status=RepositoryStatus.PENDING,
        )

        repository = await self.repository_repository.create(repository)

        return await self.ingestion_service.clone_repository(repository)

    async def retry_repository(
        self,
        repository_id: int,
        user_id: str,
    ) -> Repository:

        repository = await self._get_user_repository(
            repository_id,
            user_id,
        )

        if repository.status == RepositoryStatus.READY:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Repository is already indexed.",
            )

        if repository.status in (
            RepositoryStatus.CLONING,
            RepositoryStatus.INDEXING,
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(f"Repository is currently {repository.status.value.lower()}."),
            )

        await self.repository_repository.delete_documents(repository_id=repository_id)

        await self.embedding_service.delete_repository_embeddings(
            repository_id=repository_id
        )

        return await self.ingestion_service.clone_repository(repository)

    async def synchronize_repository(
        self,
        repository_id: int,
        user_id: str,
    ):

        repository = await self._get_user_repository(
            repository_id,
            user_id,
        )

        if repository.status != RepositoryStatus.READY:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=("Repository is not ready for synchronization."),
            )

        return await self.synchronization_service.synchronize(repository)

    async def get_repository(
        self,
        repository_id: int,
        user_id: str,
    ) -> Repository:

        return await self._get_user_repository(
            repository_id,
            user_id,
        )

    async def list_repositories(
        self,
        user_id: str,
    ):

        return await self.repository_repository.list_by_user(user_id)

    async def delete_repository(
        self,
        repository_id: int,
        user_id: str,
    ):

        repository = await self._get_user_repository(
            repository_id,
            user_id,
        )

        await self.embedding_service.delete_repository_collection(
            repository_id=repository_id,
        )

        return await self.ingestion_service.delete_repository(
            repository,
        )

    async def validate_repository_access(
        self,
        *,
        repository_id: int,
        user_id: str,
    ) -> None:

        repo = await self.repository_repository.exists_for_user(
            repository_id=repository_id,
            user_id=user_id,
        )

        if not repo:
            raise HTTPException(
                status_code=404,
                detail="Repository not found.",
            )

        return repo
