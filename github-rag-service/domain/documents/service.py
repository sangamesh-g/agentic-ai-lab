from db.models.document import Document

from domain.documents.repository import (
    DocumentRepository,
)

from domain.documents.utils import (
    detect_language,
)

from domain.indexing.service import (
    IndexingService,
)

from domain.github.service import GitService
from domain.github.constants import (
    SUPPORTED_SOURCE_EXTENSIONS,
)


class DocumentService:

    def __init__(
        self,
        document_repository: DocumentRepository,
        indexing_service: IndexingService,
    ):
        self.document_repository = (
            document_repository
        )

        self.indexing_service = (
            indexing_service
        )

    async def create_document(
        self,
        repository_id: int,
        file: dict,
    ) -> Document:

        document = Document(
            repository_id=repository_id,
            file_path=file["relative_path"],
            language=detect_language(
                file["relative_path"],
            ),
            blob_sha=file["blob_sha"],
            size_bytes=file["size_bytes"],
        )

        return await self.document_repository.create(
            document
        )

    async def index_file(
        self,
        repository_id: int,
        file: dict,
    ):

        document = await self.create_document(
            repository_id,
            file,
        )

        result = await (
            self.indexing_service
            .index_document(
                repository_id=repository_id,
                document=document,
                content=file["content"],
            )
        )

        return {
            "document": document,
            "chunks": result["chunks"],
            "symbols": result["symbols"],
        }

    async def recreate_file(
        self,
        repository_id: int,
        file: dict,
    ):

        existing = await (
            self.document_repository.get_by_path(
                repository_id,
                file["relative_path"],
            )
        )

        if existing:

            await self.document_repository.delete_document(
                existing
            )

        return await self.index_file(
            repository_id,
            file,
        )

    async def delete_file(
        self,
        repository_id: int,
        file_path: str,
    ):

        document = await (
            self.document_repository.get_by_path(
                repository_id,
                file_path,
            )
        )

        if document:

            await self.document_repository.delete_document(
                document
            )

    async def index_repository_files(
        self,
        repository_id: int,
        git_service: GitService,
    ):

        document_count = 0
        chunk_count = 0
        symbol_count = 0

        for file in git_service.iter_source_files(
            SUPPORTED_SOURCE_EXTENSIONS,
        ):

            result = await self.index_file(
                repository_id,
                file,
            )

            document_count += 1
            chunk_count += result["chunks"]
            symbol_count += result["symbols"]

        return {
            "documents": document_count,
            "chunks": chunk_count,
            "symbols": symbol_count,
        }