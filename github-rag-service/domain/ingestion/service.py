from pathlib import Path
from datetime import datetime
import shutil

from git import Repo
from git.exc import InvalidGitRepositoryError

from db.models.repository import (
    Repository,
    RepositoryStatus,
)

from domain.repositories.repository import (
    RepositoryRepository,
)

from domain.documents.repository import (
    DocumentRepository,
)

from domain.documents.service import (
    DocumentService,
)

from domain.indexing.service import IndexingService
from domain.chunks.service import ChunkService
from domain.symbols.service import SymbolService
from domain.symbols.repository import SymbolRepository
from domain.chunks.repository import ChunkRepository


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

        db = self.repository_repository.db

        repository.status = RepositoryStatus.CLONING
        repository.error_message = None
        repository.indexed_at = None

        await self.repository_repository.save(
            repository
        )

        clone_path = Path(
            repository.clone_path
        )

        clone_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        if clone_path.exists():

            if not self._is_valid_git_repo(
                clone_path
            ):

                shutil.rmtree(
                    clone_path
                )

                Repo.clone_from(
                    repository.repo_url,
                    repository.clone_path,
                )

        else:

            Repo.clone_from(
                repository.repo_url,
                repository.clone_path,
            )

        repository.status = RepositoryStatus.INDEXING

        await self.repository_repository.save(
            repository
        )

        document_repository = DocumentRepository(db)
        chunk_repository = ChunkRepository(db)
        symbol_repository = SymbolRepository(db)

        document_service = DocumentService(
            document_repository,
            IndexingService(
                ChunkService(chunk_repository),
                SymbolService(symbol_repository),
            ),
        )

        try:

            await document_repository.delete_repository_documents(
                repository.id,
                commit=False,
            )

            stats = await document_service.index_repository_files(
                repository_id=repository.id,
                clone_path=repository.clone_path,
                commit=False,
            )

            repository.document_count = stats["documents"]
            repository.chunk_count = stats["chunks"]
            repository.symbol_count = stats["symbols"]
            repository.status = RepositoryStatus.READY
            repository.indexed_at = datetime.now()
            repository.error_message = None

            await db.commit()
            await db.refresh(repository)

            return repository

        except Exception:

            await db.rollback()

            raise

    def _is_valid_git_repo(
        self,
        path: Path,
    ) -> bool:

        try:

            Repo(path)

            return True

        except InvalidGitRepositoryError:

            return False

        except Exception:

            return False
