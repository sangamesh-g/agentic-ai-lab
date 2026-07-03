import time
from datetime import datetime

from db.models.repository import (
    Repository,
    RepositoryStatus,
)

from domain.repositories.repository import (
    RepositoryRepository,
)

from domain.documents.service import (
    DocumentService,
)

from domain.embeddings.service import (
    EmbeddingService,
)

from domain.github.service import (
    GitService,
)


class IngestionService:

    def __init__(
        self,
        repository_repository: RepositoryRepository,
        document_service: DocumentService,
        embedding_service: EmbeddingService,
        git_service: GitService,
    ):

        self.repository_repository = (
            repository_repository
        )

        self.document_service = (
            document_service
        )

        self.embedding_service = (
            embedding_service
        )

        self.git_service = (
            git_service
        )

    async def clone_repository(
        self,
        repository: Repository,
    ) -> Repository:

        db = (
            self.repository_repository.db
        )

        try:

            repository.status = (
                RepositoryStatus.CLONING
            )

            repository.error_message = None

            repository.indexed_at = None

            await self.repository_repository.save(
                repository
            )

            self.git_service.clone_and_open(
                repo_url=repository.repo_url,
                clone_path=repository.clone_path,
            )

            repository.latest_commit_sha = (
                self.git_service.commit_sha
            )

            repository.status = (
                RepositoryStatus.INDEXING
            )

            await self.repository_repository.save(
                repository
            )

            start_time = (
                time.perf_counter()
            )

            stats = await (
                self.document_service
                .index_repository_files(
                    repository_id=repository.id,
                    git_service=self.git_service,
                )
            )

            embedding_count = await (
                self.embedding_service
                .generate_document_embeddings(
                    repository_id=repository.id,
                    document_ids=stats[
                        "document_ids"
                    ],
                )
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

            repository.embedding_count = (
                embedding_count
            )

            repository.status = (
                RepositoryStatus.READY
            )

            repository.indexed_at = (
                datetime.now()
            )

            repository.processing_time_seconds = (
                round(
                    time.perf_counter()
                    - start_time,
                    2,
                )
            )

            repository.error_message = None

            await self.repository_repository.save(
                repository
            )

            await db.commit()

            return repository

        except Exception as exc:

            await db.rollback()

            await self.embedding_service.delete_repository_embeddings(
                repository.id,
            )

            repository.status = (
                RepositoryStatus.FAILED
            )

            repository.error_message = (
                str(exc)
            )

            repository.processing_time_seconds = (
                None
            )

            await self.repository_repository.save(
                repository
            )

            await db.commit()

            raise