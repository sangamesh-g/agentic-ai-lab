from sqlalchemy import (
    case,
    desc,
    literal,
    or_,
    select,
)

from sqlalchemy.ext.asyncio import AsyncSession

from domain.symbols.models import Symbol
from domain.chunks.models import Chunk
from domain.documents.models import Document


class SymbolSearchRepository:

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
        Searches symbols using identifier matching.

        Ranking priority:

        1. exact qualified_name
        2. exact name
        3. qualified_name prefix
        4. name prefix
        5. partial qualified_name
        6. partial name
        """

        prefix = f"{query}%"
        contains = f"%{query}%"

        rank = case(

            (
                Symbol.qualified_name == query,
                literal(100.0),
            ),

            (
                Symbol.name == query,
                literal(90.0),
            ),

            (
                Symbol.qualified_name.ilike(prefix),
                literal(80.0),
            ),

            (
                Symbol.name.ilike(prefix),
                literal(70.0),
            ),

            (
                Symbol.qualified_name.ilike(contains),
                literal(60.0),
            ),

            (
                Symbol.name.ilike(contains),
                literal(50.0),
            ),

            else_=literal(0.0),

        ).label("rank")

        result = await self.db.execute(

            select(

                Chunk.id.label("chunk_id"),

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
                Chunk,
                Chunk.id == Symbol.chunk_id,
            )

            .join(
                Document,
                Document.id == Chunk.document_id,
            )

            .where(
                Chunk.repository_id.in_(repository_ids)
            )

            .where(

                or_(

                    Symbol.name.ilike(contains),

                    Symbol.qualified_name.ilike(contains),

                )

            )

            .order_by(
                desc(rank),
            )

            .limit(limit)

        )

        return result.all()