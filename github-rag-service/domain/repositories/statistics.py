from sqlalchemy import func
from sqlalchemy import select

from sqlalchemy.ext.asyncio import AsyncSession

from db.models.ingestion.repository import Repository
from db.models.ingestion.document import Document
from db.models.ingestion.chunk import Chunk
from db.models.symbol import Symbol


class RepositoryStatisticsService:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.db = db

    async def refresh(
        self,
        repository_id: int,
    ):

        await self.db.flush()
        repository = await self.db.get(
            Repository,
            repository_id,
        )
        #
        # -------------------------------
        # Document.chunk_count
        # -------------------------------
        #

        result = await self.db.execute(

            select(

                Chunk.document_id,

                func.count(
                    Chunk.id,
                ).label(
                    "chunk_count",
                ),

            )
            .where(
                Chunk.repository_id == repository_id,
            )
            .group_by(
                Chunk.document_id,
            )

        )

        chunk_counts = {

            document_id: count

            for document_id, count in result.all()

        }

        documents = await self.db.execute(

            select(Document).where(
                Document.repository_id == repository_id,
            )

        )

        for document in documents.scalars():

            document.chunk_count = chunk_counts.get(
                document.id,
                0,
            )

        #
        # -------------------------------
        # Repository.document_count
        # -------------------------------
        #

        document_count = await self.db.scalar(

            select(
                func.count(
                    Document.id,
                )
            ).where(
                Document.repository_id == repository_id,
            )

        )

        #
        # -------------------------------
        # Repository.chunk_count
        # -------------------------------
        #

        chunk_count = await self.db.scalar(

            select(
                func.count(
                    Chunk.id,
                )
            ).where(
                Chunk.repository_id == repository_id,
            )

        )

        #
        # -------------------------------
        # Repository.symbol_count
        # -------------------------------
        #

        symbol_count = await self.db.scalar(

            select(
                func.count(
                    Symbol.id,
                )
            ).where(
                Symbol.repository_id == repository_id,
            )

        )

        repository.document_count = (
            document_count or 0
        )

        repository.chunk_count = (
            chunk_count or 0
        )

        repository.symbol_count = (
            symbol_count or 0
        )

        await self.db.flush()