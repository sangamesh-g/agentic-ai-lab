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

import asyncio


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

        chunk_rows, symbol_rows = await asyncio.gather(
            self.chunk_repository.search_chunks(
                repository_id=request.repository_id,
                qualified_names=request.chunks,
            ),
            self.symbol_repository.search_symbols(
                repository_id=request.repository_id,
                names=request.symbols,
            ),
        )

        results: dict[int, SearchResult] = {}

        for row in chunk_rows:
            results[row.id] = self._to_search_result(
                chunk_id=row.id,
                row=row,
            )

        for row in symbol_rows:
            if row.chunk_id not in results:
                results[row.chunk_id] = self._to_search_result(
                    chunk_id=row.chunk_id,
                    row=row,
                )

        search_results = list(results.values())

        context = self.context_builder.build(search_results)

        return RetrievalResponse(
            context=context,
            results=search_results,
        )

    def _to_search_result(
        self,
        *,
        chunk_id: int,
        row,
    ) -> SearchResult:
        return SearchResult(
            chunk_id=chunk_id,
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