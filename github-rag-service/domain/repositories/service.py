from fastapi import HTTPException
from fastapi import status

from db.models.repository import Repository
from db.models.repository import RepositoryStatus

from domain.repositories.repository import (
    RepositoryRepository,
)
from domain.github.service import GithubService
from domain.ingestion.service import IngestionService


class RepositoryService:

    def __init__(
        self,
        repository_repository: RepositoryRepository,
    ):
        self.repository_repository = repository_repository

    async def create_repository(
        self,
        user_id: str,
        repo_url: str,
    ) -> Repository:

        existing_repository = (
            await self.repository_repository
            .get_by_user_and_repo_url(
                user_id=user_id,
                repo_url=repo_url,
            )
        )

        if existing_repository.status == RepositoryStatus.READY:

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Repository already indexed"
            )

        if existing_repository.status == RepositoryStatus.FAILED:

            ingestion_service = IngestionService(
                self.repository_repository
            )

            await ingestion_service.clone_repository(
                existing_repository
            )

            return existing_repository

        if existing_repository.status == RepositoryStatus.PENDING:

            ingestion_service = IngestionService(
                self.repository_repository
            )

            await ingestion_service.clone_repository(
                existing_repository
            )

            return existing_repository

        if existing_repository.status == RepositoryStatus.CLONING:

            raise HTTPException(
                status_code=409,
                detail="Repository is currently cloning"
            )

        if existing_repository.status == RepositoryStatus.INDEXING:

            raise HTTPException(
                status_code=409,
                detail="Repository is currently indexing"
            )

        github_service = GithubService()

        clone_path = (
            github_service.get_clone_path(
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

        repository = (
            await self.repository_repository
            .create(repository)
        )

        ingestion_service = IngestionService(
            self.repository_repository
        )

        await ingestion_service.clone_repository(
            repository
        )

        return repository

    async def retry_repository(
        self,
        repository_id: int,
        user_id: str,
    ) -> Repository:

        repository = (
            await self.repository_repository
            .get_by_id(repository_id)
        )

        if not repository:

            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Repository not found",
            )

        if repository.user_id != user_id:

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )

        if (
            repository.status
            == RepositoryStatus.CLONING
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Repository is currently cloning",
            )

        if (
            repository.status
            == RepositoryStatus.INDEXING
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Repository is currently indexing",
            )

        ingestion_service = IngestionService(
            self.repository_repository
        )

        await ingestion_service.clone_repository(
            repository
        )

        return repository

    async def get_repository(
        self,
        repository_id: int,
        user_id: str,
    ) -> Repository:

        repository = (
            await self.repository_repository
            .get_by_id(repository_id)
        )

        if not repository:

            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Repository not found",
            )

        if repository.user_id != user_id:

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )

        return repository

    async def list_repositories(
        self,
        user_id: str,
    ):

        return (
            await self.repository_repository
            .list_by_user(user_id)
        )