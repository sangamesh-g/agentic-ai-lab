import time
from datetime import datetime

from db.models import (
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

from domain.repositories.statistics import (
    RepositoryStatisticsService,
)
from domain.tree.service import RepositoryTreeService

from sqlalchemy.ext.asyncio import AsyncSession
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer
import logging

logger = logging.getLogger(__name__)


class IngestionService:

    def __init__(
        self,
        db: AsyncSession,
        client:QdrantClient,
        embedding_model:SentenceTransformer,
    ):

        self.repository_repository = (
            RepositoryRepository(db)
        )

        self.document_service = (
            DocumentService(db)
        )

        self.embedding_service = (
            EmbeddingService(db,client, embedding_model)
        )

        self.git_service = (
            GitService()
        )

        self.statistics=RepositoryStatisticsService(db)

        self.tree_service = RepositoryTreeService(db)

    async def clone_repository(
        self,
        repository: Repository,
    ) -> Repository:

        db = (
            self.repository_repository.db
        )
        # Keep the identifier before any flush can fail.  SQLAlchemy expires
        # mapped attributes after a failed flush, so reading ``repository.id``
        # inside the exception handler would otherwise raise PendingRollbackError
        # and hide the original database error.
        repository_id = repository.id

        try:

            repository.status = (
                RepositoryStatus.CLONING
            )

            repository.error_message = None

            repository.indexed_at = None

            await self.repository_repository.save(
                repository
            )

            self.git_service.prepare_repository(
                repo_url=repository.repo_url,
                clone_path=repository.clone_path,
            )

            repository.latest_commit_sha = (
                self.git_service.latest_commit_sha()
            )

            await self.tree_service.generate_and_save_tree(
                repository_id=repository.id,
                clone_path=repository.clone_path,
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

            await (
                self.embedding_service
                .generate_document_embeddings(
                    repository_id=repository.id,
                    document_ids=stats[
                        "document_ids"
                    ],
                )
            )

            await self.statistics.refresh(
                repository.id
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
                repository_id,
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

    async def delete_repository(
        self,
        repository: Repository,
    ):
        
        # await self.embedding_service.delete_repository_embeddings(
        #     repository.id,
        # )

        try:
            self.git_service.delete_clone(
                repository.clone_path,
            )

        except Exception as exc:
            logger.error(
                "Error deleting clone: %s",
                exc,
            )


        await self.repository_repository.delete(
            repository,
        )

        await self.repository_repository.db.commit()

        return {
            "message": "Repository deleted successfully.",
        }
