from sqlalchemy import select
from sqlalchemy import delete

from sqlalchemy.ext.asyncio import AsyncSession

from db.models.chunk import Chunk


class ChunkRepository:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.db = db

    async def bulk_create(
        self,
        chunks: list[Chunk],
    ):

        self.db.add_all(chunks)

        await self.db.commit()

    async def delete_document_chunks(
        self,
        document_id: int,
    ):

        await self.db.execute(
            delete(Chunk).where(
                Chunk.document_id == document_id
            )
        )

        await self.db.commit()

    async def get_document_chunks(
        self,
        document_id: int,
    ):

        result = await self.db.execute(
            select(Chunk).where(
                Chunk.document_id == document_id
            )
        )

        return result.scalars().all()