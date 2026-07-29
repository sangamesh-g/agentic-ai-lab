from sqlalchemy import (
    case,
    desc,
    literal,
    or_,
    and_,
    select,
)

from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Chunk
from db.models import Document
from db.models import Symbol
from components.tools.retrieval.schemas import SymbolLookupRequest

class SymbolSearchRepository:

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
        Searches symbols using identifier matching.

        Ranking priority:

        1. exact qualified_name
        2. exact name
        3. qualified_name prefix
        4. name prefix
        5. partial qualified_name
        6. partial name
        """

        conditions = []

        score = literal(0.0)

        for term in terms:

            prefix = f"{term}%"

            contains = f"%{term}%"

            conditions.extend(

                [

                    Symbol.name.ilike(
                        contains
                    ),

                    Symbol.qualified_name.ilike(
                        contains
                    ),

                ]

            )

            score += case(

                (
                    Symbol.qualified_name == term,
                    literal(100.0),
                ),

                (
                    Symbol.name == term,
                    literal(90.0),
                ),

                (
                    Symbol.qualified_name.ilike(
                        prefix
                    ),
                    literal(80.0),
                ),

                (
                    Symbol.name.ilike(
                        prefix
                    ),
                    literal(70.0),
                ),

                (
                    Symbol.qualified_name.ilike(
                        contains
                    ),
                    literal(60.0),
                ),

                (
                    Symbol.name.ilike(
                        contains
                    ),
                    literal(50.0),
                ),

                else_=literal(0.0),

            )

        rank = score.label(
            "rank"
        )

        stmt = (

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
                Chunk.repository_id == repository_id,
            )

            .where(
                or_(*conditions),
            )

            #
            # PostgreSQL DISTINCT ON
            #
            .distinct(
                Chunk.id,
            )

            #
            # Required ordering:
            # DISTINCT column first,
            # then highest rank for that chunk.
            #
            .order_by(
                Chunk.id,
                desc(rank),
            )

            .limit(limit)

        )

        result = await self.db.execute(
            stmt
        )

        return result.all()


    async def search_symbols(
        self,
        repository_id: int,
        requests: list[SymbolLookupRequest],
    ):
        """
        Retrieve chunks containing the requested symbols,
        optionally constrained to a specific file.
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
                Chunk.id.label("chunk_id"),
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
                Symbol,
                Symbol.chunk_id == Chunk.id,
            )

            .join(
                Document,
                Document.id == Chunk.document_id,
            )

            .where(
                Chunk.repository_id == repository_id,
            )

            .where(
                or_(*conditions),
            )

            .distinct(
                Chunk.id,
            )

        )

        return result.all()