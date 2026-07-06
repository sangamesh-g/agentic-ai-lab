from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.chunks.models import Chunk
from domain.documents.models import Document


class FullTextSearchRepository:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.db = db

    async def search(
        self,
        repository_ids: list[int],
        query: str,
        limit: int,
    ):
        """
        Performs PostgreSQL full-text search over indexed chunks.
        """

        ts_query = func.plainto_tsquery(
            "simple",
            query,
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
                Chunk.repository_id.in_(
                    repository_ids
                )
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