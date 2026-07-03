from fastapi import HTTPException
from fastapi import status

from db.models.repository import Repository
from db.models.repository import RepositoryStatus

from core.state import state
from domain.repositories.repository import (
    RepositoryRepository,
)
from domain.github.service import GitService
from domain.ingestion.service import IngestionService
from domain.embeddings.service import EmbeddingService
from domain.embeddings.repository import EmbeddingRepository
from domain.chunks.repository import ChunkRepository
from domain.synchronization.service import SynchronizationService

import shutil
from pathlib import Path
import time

from sqlalchemy.ext.asyncio import AsyncSession
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

class RepositoryService:

    def __init__(
        self,
        db: AsyncSession,
        qdrant: QdrantClient,
        embedding_model:SentenceTransformer,
    ):

        self.repository_repository = (
            RepositoryRepository(db)
        )

        self.ingestion_service = (
            IngestionService(db, qdrant, embedding_model)
        )

        self.synchronization_service = (
            SynchronizationService(db, qdrant, embedding_model)
        )

        self.git_service = (
            GitService()
        )

    async def _get_user_repository(
        self,
        repository_id: int,
        user_id: str,
    ) -> Repository:

        repository = await (
            self.repository_repository.get_by_id(
                repository_id
            )
        )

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

        repository = await (
            self.repository_repository
            .get_by_user_and_repo_url(
                user_id=user_id,
                repo_url=repo_url,
            )
        )

        if repository:

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Repository already exists.",
            )

        clone_path = (
            self.git_service.clone_path(
                user_id=user_id,
                repo_url=repo_url,
            )
        )

        repository = Repository(
            user_id=user_id,
            repo_url=repo_url,
            clone_path=clone_path,
            status=RepositoryStatus.PENDING,
        )

        repository = await (
            self.repository_repository.create(
                repository
            )
        )

        return await (
            self.ingestion_service
            .clone_repository(
                repository
            )
        )

    async def retry_repository(
        self,
        repository_id: int,
        user_id: str,
    ) -> Repository:

        repository = await self._get_user_repository(
            repository_id,
            user_id,
        )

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
                detail=(
                    "Repository is currently "
                    f"{repository.status.value.lower()}."
                ),
            )

        return await (
            self.ingestion_service
            .clone_repository(
                repository
            )
        )

    async def synchronize_repository(
        self,
        repository_id: int,
        user_id: str,
    ):

        repository = await self._get_user_repository(
            repository_id,
            user_id,
        )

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

        if repository.status != RepositoryStatus.READY:

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Repository is not ready "
                    "for synchronization."
                ),
            )

        return await (
            self.synchronization_service
            .synchronize(
                repository
            )
        )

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

        return await (
            self.repository_repository
            .list_by_user(
                user_id
            )
        )

    async def delete_repository(
        self,
        repository_id: int,
        user_id: str,
    ):

        repository = await self._get_user_repository(
            repository_id,
            user_id,
        )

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

        await self.embedding_service.delete_repository_embeddings(
            repository.id,
        )

        if repository.clone_path:

            clone_path = Path(
                repository.clone_path
            )

            if clone_path.exists():

                shutil.rmtree(
                    clone_path,
                    ignore_errors=True,
                )

        await self.repository_repository.delete(
            repository
        )

        await self.repository_repository.db.commit()

        return {
            "message":
                "Repository deleted successfully."
        }

    async def _get_user_repository(
        self,
        repository_id: int,
        user_id: str,
    ) -> Repository:

        repository = await (
            self.repository_repository.get_by_id(
                repository_id
            )
        )

        if repository is None:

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