from components.agents.retrieval.schemas import (
    TargetedRetrievalRequest,
)
from components.retrieval.schemas import (
    RetrievalResponse,
    RetrievalScores,
    SearchResult,
)
from components.context.service import ContextBuilder
from domain.search.full_text_repository import FullTextSearchRepository
from domain.search.symbol_repository import SymbolSearchRepository
from sqlalchemy.ext.asyncio import AsyncSession


class TargetedRetrievalTool:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.chunk_repository = FullTextSearchRepository(db)
        self.symbol_repository = SymbolSearchRepository(db)
        self.context_builder = ContextBuilder()

    async def execute(
        self,
        request: TargetedRetrievalRequest,
    ) -> RetrievalResponse:

        chunk_rows = await self.chunk_repository.search_chunks(
            repository_id=request.repository_id,
            qualified_names=request.chunks,
        )

        symbol_rows = await self.symbol_repository.search_symbols(
            repository_id=request.repository_id,
            names=request.symbols,
        )

        results: list[SearchResult] = []

        seen: set[int] = set()

        for row in chunk_rows:

            if row.id in seen:
                continue

            seen.add(row.id)

            results.append(

                SearchResult(

                    chunk_id=row.id,

                    repository_id=row.repository_id,

                    document_id=row.document_id,

                    scores=RetrievalScores(),

                    content=row.content,

                    file_path=row.file_path,

                    qualified_name=row.qualified_name,

                    chunk_type=row.chunk_type,

                    start_line=row.start_line,

                    end_line=row.end_line,

                )

            )

        for row in symbol_rows:

            if row.chunk_id in seen:
                continue

            seen.add(row.chunk_id)

            results.append(

                SearchResult(

                    chunk_id=row.chunk_id,

                    repository_id=row.repository_id,

                    document_id=row.document_id,

                    scores=RetrievalScores(),

                    content=row.content,

                    file_path=row.file_path,

                    qualified_name=row.qualified_name,

                    chunk_type=row.chunk_type,

                    start_line=row.start_line,

                    end_line=row.end_line,

                )

            )

        context = self.context_builder.build(
            results,
        )

        return RetrievalResponse(
            context=context,
            results=results,
        )