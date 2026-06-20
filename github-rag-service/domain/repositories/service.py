from fastapi import HTTPException
from fastapi import status

from db.models.repository import Repository
from db.models.repository import RepositoryStatus

from domain.repositories.repository import (
    RepositoryRepository,
)
from domain.github.service import GithubService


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

        if existing_repository:

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Repository already exists",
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