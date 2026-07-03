from datetime import datetime

from db.models.repository import (
    Repository,
)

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


class SynchronizationService:

    def __init__(
        self,
        repository_repository: RepositoryRepository,
        document_service: DocumentService,
        embedding_service: EmbeddingService,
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

    async def synchronize(
        self,
        repository: Repository,
    ):

        git = GitService(
            repository.clone_path
        )

        if not git.has_new_commit(
            repository.latest_commit_sha
        ):

            return {
                "updated": False,
                "message": "Repository is already up to date.",
            }

        old_commit = (
            repository.latest_commit_sha
        )

        git.pull()

        new_commit = (
            git.latest_commit_sha()
        )

        changes = git.changed_files(
            old_commit,
            new_commit,
        )

        changed_documents = 0

        for change in changes:

            #
            # ADDED
            #
            if (
                change.change_type
                == GitChangeType.ADDED
            ):

                file = git.source_file(
                    change.new_path
                )

                await self.document_service\
                    .index_file(
                        repository.id,
                        file,
                    )

                changed_documents += 1

            #
            # MODIFIED
            #
            elif (
                change.change_type
                == GitChangeType.MODIFIED
            ):

                file = git.source_file(
                    change.new_path
                )

                await self.document_service\
                    .recreate_file(
                        repository.id,
                        file,
                    )

                changed_documents += 1

            #
            # DELETED
            #
            elif (
                change.change_type
                == GitChangeType.DELETED
            ):

                await self.document_service\
                    .delete_file(
                        repository.id,
                        change.old_path,
                    )

                changed_documents += 1

            #
            # RENAMED
            #
            elif (
                change.change_type
                == GitChangeType.RENAMED
            ):

                #
                # delete old
                #

                await self.document_service\
                    .delete_file(
                        repository.id,
                        change.old_path,
                    )

                #
                # create new
                #

                file = git.source_file(
                    change.new_path
                )

                await self.document_service\
                    .index_file(
                        repository.id,
                        file,
                    )

                changed_documents += 1

        #
        # rebuild embeddings
        #

        await self.embedding_service\
            .index_repository(
                repository.id
            )

        repository.latest_commit_sha = (
            new_commit
        )

        repository.indexed_at = (
            datetime.now()
        )

        await self.repository_repository.save(
            repository
        )

        await self.repository_repository.db.commit()

        return {

            "updated": True,

            "changed_documents":
                changed_documents,

            "latest_commit":
                new_commit,
        }