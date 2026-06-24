from pathlib import Path

from db.models.document import Document

from domain.documents.repository import (
    DocumentRepository,
)

from domain.documents.utils import (
    calculate_file_hash,
    detect_language,
)

from domain.indexing.service import (
    IndexingService,
)


SUPPORTED_EXTENSIONS = {
    ".py",
    ".js",
    ".ts",
    ".tsx",
    ".java",
    ".go",
    ".rs",
    ".cpp",
    ".c",
    ".cs",
    ".md",
    ".json",
    ".yaml",
    ".yml",
}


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

    async def index_repository_files(
        self,
        repository_id: int,
        clone_path: str,
        commit: bool = True,
    ):

        root_path = Path(clone_path)

        document_count = 0
        chunk_count = 0
        symbol_count = 0

        for file_path in root_path.rglob("*"):

            if not file_path.is_file():
                continue

            if ".git" in file_path.parts:
                continue

            if (
                file_path.suffix.lower()
                not in SUPPORTED_EXTENSIONS
            ):
                continue

            try:

                content = file_path.read_text(
                    encoding="utf-8"
                )

            except Exception:

                continue

            relative_path = str(
                file_path.relative_to(root_path)
            )

            document = Document(
                repository_id=repository_id,
                file_path=relative_path,
                language=detect_language(
                    relative_path
                ),
                file_hash=calculate_file_hash(
                    content
                ),
                size_bytes=len(
                    content.encode("utf-8")
                ),
            )

            document = (
                await self.document_repository
                .create(
                    document,
                    commit=commit,
                )
            )

            result = (
                await self.indexing_service
                .index_document(
                    repository_id=repository_id,
                    document=document,
                    absolute_file_path=str(
                        file_path
                    ),
                    commit=commit,
                )
            )

            document_count += 1

            if result:

                chunk_count += result.get(
                    "chunks",
                    0,
                )

                symbol_count += result.get(
                    "symbols",
                    0,
                )

        await self.document_repository.db.flush()

        return {
            "documents": document_count,
            "symbols": symbol_count,
            "chunks": chunk_count,
        }