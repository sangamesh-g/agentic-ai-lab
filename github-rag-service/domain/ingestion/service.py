from pathlib import Path
import time
import shutil
from datetime import datetime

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
from domain.embeddings.service import EmbeddingService
from domain.github.context import GitContext
import traceback

class IngestionService:

    def __init__(
        self,
        repository_repository: RepositoryRepository,
        embedding_service: EmbeddingService,
    ):
        self.repository_repository = (
            repository_repository
        )

        self.embedding_service = (
            embedding_service
        )

    async def clone_repository(
        self,
        repository: Repository,
    ) -> Repository:

        try:

            repository.status = (
                RepositoryStatus.CLONING
            )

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

                    try:
                        shutil.rmtree(clone_path)
                    except Exception:
                        traceback.print_exc()
                        print("Failed path:", clone_path)
                        raise

                    Repo.clone_from(
                        repository.repo_url,
                        repository.clone_path,
                    )

            else:

                Repo.clone_from(
                    repository.repo_url,
                    repository.clone_path,
                )

            git_context = GitContext(repository.clone_path)

            repository.latest_commit_sha = (
                git_context.commit_sha
            )

            start_time = time.perf_counter()

            repository.status = (
                RepositoryStatus.INDEXING
            )

            await self.repository_repository.save(
                repository
            )

            document_repository = (
                DocumentRepository(
                    self.repository_repository.db
                )
            )

            chunk_repository = ChunkRepository(
                self.repository_repository.db
            )

            symbol_repository = SymbolRepository(
                self.repository_repository.db
            )

            document_service = DocumentService(
                document_repository,
                IndexingService(
                    ChunkService(
                        chunk_repository
                    ),
                    SymbolService(
                        symbol_repository
                    ),
                )
            )

            await document_repository.delete_repository_documents(
                repository.id
            )

            stats = await document_service.index_repository_files(
                    repository_id=repository.id,
                    clone_path=repository.clone_path,
                    git_context=git_context,
                )
            
            embedding_stats = await self.embedding_service.index_repository(
                repository.id
            )

            repository.document_count = (
                stats["documents"]
            )

            repository.chunk_count = (
                stats["chunks"]
            )

            repository.symbol_count = (
                stats["symbols"]
            )

            repository.embedding_count = embedding_stats

            repository.status = (
                RepositoryStatus.READY
            )

            repository.indexed_at = (
                datetime.now()
            )

            repository.error_message = None

            repository.processing_time_seconds = round(
                time.perf_counter() - start_time,
                2,
            )

            await self.repository_repository.save(
                repository
            )

            return repository

        except Exception as exc:

            repository.status = (
                RepositoryStatus.FAILED
            )

            await self.embedding_service.delete_repository_embeddings(
                repository.id
            )

            repository.error_message = str(exc)

            await self.repository_repository.save(
                repository
            )

            repository.processing_time_seconds = None

            raise

    def _is_valid_git_repo(
        self,
        path: Path,
    ) -> bool:
        try:
            repo = Repo(path)
            repo.close()
            del repo
            return True

        except InvalidGitRepositoryError:
            return False