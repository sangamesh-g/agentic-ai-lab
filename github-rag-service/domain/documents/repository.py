from sqlalchemy import select
from sqlalchemy import delete

from sqlalchemy.ext.asyncio import AsyncSession

from db.models.ingestion.document import Document


class DocumentRepository:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.db = db

    async def create(
        self,
        document: Document,
    ) -> Document:

        self.db.add(document)

        await self.db.flush()

        await self.db.refresh(document)

        return document

    async def save(
        self,
        document: Document,
    ) -> Document:

        await self.db.flush()

        await self.db.refresh(document)

        return document

    async def bulk_create(
        self,
        documents: list[Document],
    ) -> list[Document]:

        self.db.add_all(documents)

        await self.db.flush()

        for document in documents:
            await self.db.refresh(document)

        return documents

    async def get_by_id(
        self,
        document_id: int,
    ) -> Document | None:

        result = await self.db.execute(

            select(Document).where(
                Document.id == document_id
            )

        )

        return result.scalar_one_or_none()

    async def get_by_path(
        self,
        repository_id: int,
        file_path: str,
    ) -> Document | None:

        result = await self.db.execute(

            select(Document).where(

                Document.repository_id == repository_id,

                Document.file_path == file_path,

            )

        )

        return result.scalar_one_or_none()

    async def get_by_blob_sha(
        self,
        repository_id: int,
        blob_sha: str,
    ) -> Document | None:

        result = await self.db.execute(

            select(Document).where(

                Document.repository_id == repository_id,

                Document.blob_sha == blob_sha,

            )

        )

        return result.scalar_one_or_none()

    async def list_repository_documents(
        self,
        repository_id: int,
    ) -> list[Document]:

        result = await self.db.execute(

            select(Document).where(

                Document.repository_id == repository_id

            )

        )

        return result.scalars().all()

    async def delete_document(
        self,
        document: Document,
    ):

        await self.db.delete(document)

        await self.db.flush()

    async def delete_repository_documents(
        self,
        repository_id: int,
    ):

        await self.db.execute(

            delete(Document).where(

                Document.repository_id == repository_id
            )
        )

        await self.db.flush()