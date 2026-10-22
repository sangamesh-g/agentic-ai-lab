from dataclasses import dataclass
from datetime import datetime
import time

from db.models import Repository

from domain.documents.service import (
    DocumentService,
)

from domain.embeddings.service import (
    EmbeddingService,
)

from domain.github.schemas import (
    GitChangeType,
)

from domain.github.service import (
    GitService,
)

from domain.repositories.repository import (
    RepositoryRepository,
)

from domain.repositories.statistics import (
    RepositoryStatisticsService,
)

from domain.tree.service import (
    RepositoryTreeService,
)


@dataclass
class SyncState:

    deleted_document_ids: list[int]

    new_files: list[dict]

    new_document_ids: list[int]

    documents: int = 0

    chunks: int = 0

    symbols: int = 0

from sqlalchemy.ext.asyncio import AsyncSession
from qdrant_client import QdrantClient

class SynchronizationService:

    def __init__(
        self,
        db: AsyncSession,
        qdrant: QdrantClient,
        embedding_model,
    ):

        self.repository_repository = (
            RepositoryRepository(db)
        )

        self.document_service = (
            DocumentService(db)
        )

        self.embedding_service = (
            EmbeddingService(db, qdrant, embedding_model)
        )

        self.git_service = (
            GitService()
        )

        self.statistics = (
            RepositoryStatisticsService(db)
        )

        self.tree_service = (
            RepositoryTreeService(db)
        )


    async def synchronize(
        self,
        repository: Repository,
    ):

        db = self.repository_repository.db

        git = self.git_service

        git.open(
            repository.clone_path
        )

        if not git.has_new_commit(
            repository.latest_commit_sha,
        ):

            return {
                "updated": False,
                "message":
                    "Repository already up to date.",
            }

        start = time.perf_counter()

        old_commit = repository.latest_commit_sha

        try:

            git.pull()

            new_commit = git.commit_sha

            changes = git.changed_files(
                old_commit,
                new_commit,
            )

            state = SyncState(
                deleted_document_ids=[],
                new_files=[],
                new_document_ids=[],
            )

            #
            # -------------------------
            # Phase 1: Detect changes
            # -------------------------
            #

            for change in changes:

                # Existing document
                if change.old_path:

                    document = await (
                        self.document_service
                        .get_document(
                            repository.id,
                            change.old_path,
                        )
                    )

                    if document:
                        state.deleted_document_ids.append(
                            document.id
                        )

                # Files that must be indexed
                if (
                    change.change_type
                    != GitChangeType.DELETED
                ):
                    state.new_files.append(
                        git.source_file(
                            change.new_path
                        )
                    )

            #
            # -------------------------
            # Phase 2: Delete vectors
            # -------------------------
            #

            await self.embedding_service\
                .delete_document_embeddings(
                    repository.id,
                    state.deleted_document_ids,
                )

            #
            # -------------------------
            # Delete documents
            # -------------------------
            #

            for document_id in (
                state.deleted_document_ids
            ):

                document = await (
                    self.document_service
                    .document_repository
                    .get_by_id(
                        document_id
                    )
                )

                if document:

                    await self.document_service\
                        .delete_document(
                            document
                        )

            #
            # -------------------------
            # Index new files
            # -------------------------
            #

            for file in state.new_files:

                result = await (
                    self.document_service
                    .index_file(
                        repository.id,
                        file,
                    )
                )

                state.new_document_ids.append(
                    result["document"].id
                )

                state.documents += 1

                state.chunks += (
                    result["chunks"]
                )

                state.symbols += (
                    result["symbols"]
                )

            #
            # -------------------------
            # Generate embeddings
            # -------------------------
            #

            embedding_count = await (
                self.embedding_service
                .generate_document_embeddings(
                    repository.id,
                    state.new_document_ids,
                )
            )

            repository.latest_commit_sha = (
                new_commit
            )

            repository.indexed_at = (
                datetime.now()
            )

            repository.processing_time_seconds = round(
                time.perf_counter() - start,
                2,
            )

            await self.statistics.refresh(
                repository.id
            )

            await self.repository_repository.save(
                repository
            )

            #
            # -------------------------
            # Phase 9: Generate tree
            # -------------------------
            #

            await self.tree_service.generate_and_save_tree(
                repository_id=repository.id,
                clone_path=repository.clone_path,
            )

            await db.commit()

            return {

                "updated": True,

                "documents":
                    state.documents,

                "chunks":
                    state.chunks,

                "symbols":
                    state.symbols,

                "embeddings":
                    embedding_count,

                "latest_commit":
                    new_commit,

            }

        except Exception:

            await db.rollback()

            raise
