from fastapi import HTTPException
from fastapi import status

from db.models.repository import Repository
from db.models.repository import RepositoryStatus

from domain.repositories.repository import (
    RepositoryRepository,
)
from domain.github.service import GithubService

from worker.tasks.repository_tasks import (
    ingest_repository_task,
)

import shutil
from pathlib import Path

class RepositoryService:

    def __init__(
        self,
        repository_repository: RepositoryRepository,
    ):
        self.repository_repository = repository_repository

    def _enqueue_ingestion(
        self,
        repository: Repository,
    ) -> None:

        ingest_repository_task.delay(
            repository.id
        )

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
            if existing_repository.status == RepositoryStatus.READY:

                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Repository already indexed"
                )

            if existing_repository.status in (
                RepositoryStatus.CLONING,
                RepositoryStatus.INDEXING,
            ):

                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"Repository is currently "
                        f"{existing_repository.status.value.lower()}"
                    ),
                )

            if existing_repository.status in (
                RepositoryStatus.FAILED,
                RepositoryStatus.PENDING,
            ):

                existing_repository.status = (
                    RepositoryStatus.PENDING
                )
                existing_repository.error_message = None

                await self.repository_repository.save(
                    existing_repository
                )

                self._enqueue_ingestion(
                    existing_repository
                )

                return existing_repository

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

        self._enqueue_ingestion(repository)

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

        if repository.status in (
            RepositoryStatus.CLONING,
            RepositoryStatus.INDEXING,
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Repository is currently "
                    f"{repository.status.value.lower()}"
                ),
            )

        if repository.status == RepositoryStatus.READY:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Repository is already indexed",
            )

        repository.status = RepositoryStatus.PENDING
        repository.error_message = None

        await self.repository_repository.save(
            repository
        )

        self._enqueue_ingestion(repository)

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
    
    async def delete_repository(
        self,
        repository_id: int,
        user_id: str,
    ):
        repository = await (
        self.repository_repository
        .get_by_id(repository_id)
        )
        if not repository:
            raise ValueError(
                "Repository not found"
            )

        if repository.user_id != user_id:

            raise PermissionError(
                "Not authorized"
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
                "Repository deleted successfully"
        }
