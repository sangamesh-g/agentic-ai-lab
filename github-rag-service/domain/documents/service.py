from pathlib import Path

from db.models.document import Document

from domain.documents.repository import (
    DocumentRepository,
)

from domain.documents.utils import (
    calculate_file_hash,
    detect_language,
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
    ):
        self.document_repository = (
            document_repository
        )

    async def index_repository_files(
        self,
        repository_id: int,
        clone_path: str,
    ):

        root_path = Path(clone_path)

        documents: list[Document] = []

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

            documents.append(document)

        if documents:

            await self.document_repository.bulk_create(
                documents
            )

        return len(documents)