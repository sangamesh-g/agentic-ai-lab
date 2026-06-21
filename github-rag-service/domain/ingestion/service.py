from datetime import datetime
from pathlib import Path

from git import Repo

from db.models.repository import (
    Repository,
    RepositoryStatus,
)

from domain.repositories.repository import (
    RepositoryRepository,
)

import shutil

class IngestionService:

    def __init__(
        self,
        repository_repository: RepositoryRepository,
    ):
        self.repository_repository = (
            repository_repository
        )

    async def clone_repository(
        self,
        repository: Repository,
    ) -> Repository:

        repository.status = (
            RepositoryStatus.CLONING
        )

        await self.repository_repository.save(
            repository
        )

        try:

            clone_path = Path(
                repository.clone_path
            )

            clone_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            if clone_path.exists():

                if not is_valid_git_repo(clone_path):

                    shutil.rmtree(clone_path)

                    Repo.clone_from(
                        repository.repo_url,
                        repository.clone_path,
                    )

            else:

                Repo.clone_from(
                    repository.repo_url,
                    repository.clone_path,
                )

            repository.status = (
                RepositoryStatus.INDEXING
            )

            repository.indexed_at = (
                datetime.now()
            )

            repository.error_message = None

        except Exception as exc:

            repository.status = (
                RepositoryStatus.FAILED
            )

            repository.error_message = str(exc)

        await self.repository_repository.save(
            repository
        )

        return repository


from git.exc import InvalidGitRepositoryError

def is_valid_git_repo(
    path: Path,
) -> bool:

    try:
        Repo(path)
        return True

    except InvalidGitRepositoryError:
        return False

    except Exception:
        return False