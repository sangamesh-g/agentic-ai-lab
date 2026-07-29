from sqlalchemy import func, select , and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Chunk
from db.models import Document
from components.tools.retrieval.schemas import ChunkLookupRequest

class FullTextSearchRepository:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.db = db

    async def search(
        self,
        repository_id: int,
        terms: list[str],
        limit: int,
    ):
        """
        Performs PostgreSQL full-text search over indexed chunks.
        """

        if not terms:
            return []

        ts_query = func.to_tsquery(
            "simple",
            " | ".join(terms),
        )

        rank = func.ts_rank_cd(
            Chunk.search_vector,
            ts_query,
        ).label("rank")
        # CD = Cover Density
        # It additionally rewards terms appearing close together.

        result = await self.db.execute(

            select(
                Chunk.id,
                Chunk.repository_id,
                Chunk.document_id,
                Chunk.content,
                Chunk.chunk_type,
                Chunk.qualified_name,
                Chunk.start_line,
                Chunk.end_line,
                Document.file_path,
                rank,
            )

            .join(
                Document,
                Document.id == Chunk.document_id,
            )

            .where(
                Chunk.repository_id == repository_id
            )

            .where(
                Chunk.search_vector.op("@@")(
                    ts_query
                )
            )

            .order_by(
                rank.desc(),
            )

            .limit(
                limit,
            )

        )

        return result.all()


    async def search_chunks(
        self,
        repository_id: int,
        requests: list[ChunkLookupRequest],
    ):
        """
        Retrieve chunks by qualified names, optionally constrained to a file.
        """

        if not requests:
            return []

        request_condition = []

        for request in requests:
            conditions = []

            if request.id is not None:
                conditions.append(
                    Chunk.id == request.id
                )

            if request.qualified_name:
                conditions.append(
                    Chunk.qualified_name == request.qualified_name
                )

            if request.file_path:
                conditions.append(
                    Document.file_path == request.file_path
                )

            request_condition.append(
                and_(*conditions)
            )

        result = await self.db.execute(

            select(
                Chunk.id,
                Chunk.repository_id,
                Chunk.document_id,
                Chunk.content,
                Chunk.chunk_type,
                Chunk.qualified_name,
                Chunk.start_line,
                Chunk.end_line,
                Document.file_path,
            )

            .join(
                Document,
                Document.id == Chunk.document_id,
            )

            .where(
                Chunk.repository_id == repository_id,
            )

            .where(
                or_(*request_condition),
            )

        )

        return result.all()