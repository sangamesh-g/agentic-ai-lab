from sqlalchemy import select
from sqlalchemy import delete

from sqlalchemy.ext.asyncio import AsyncSession

from db.models.document import Document


class DocumentRepository:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.db = db

    async def create(
        self,
        document: Document,
        commit: bool = True,
    ) -> Document:

        self.db.add(document)

        if commit:
            await self.db.commit()
            await self.db.refresh(document)
        else:
            await self.db.flush()
            await self.db.refresh(document)

        return document

    async def save(
        self,
        document: Document,
    ) -> Document:

        await self.db.commit()

        await self.db.refresh(document)

        return document

    async def bulk_create(
        self,
        documents: list[Document],
    ):

        self.db.add_all(documents)

        await self.db.flush()

        return documents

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

    async def delete_repository_documents(
        self,
        repository_id: int,
        commit: bool = True,
    ):

        await self.db.execute(
            delete(Document).where(
                Document.repository_id == repository_id
            )
        )

        if commit:
            await self.db.commit()
        else:
            await self.db.flush()