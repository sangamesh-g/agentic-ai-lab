from components.agents.retrieval.schemas import (
    TargetedRetrievalRequest,
)
from components.retrieval.schemas import (
    RetrievalResponse,
    RetrievalScores,
    SearchResult,
)
from components.context.builder import ContextBuilder
from components.context.expander import ContextExpander
from domain.search.full_text_repository import FullTextSearchRepository
from domain.search.symbol_repository import SymbolSearchRepository
from sqlalchemy.ext.asyncio import AsyncSession
from components.utils.context import merge_contexts
import asyncio
from utils.measure import measure_time
from components.context.schemas import RetrievedContext


class TargetedRetrievalTool:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.chunk_repository = FullTextSearchRepository(db)
        self.symbol_repository = SymbolSearchRepository(db)
        self.context_builder = ContextBuilder()
        self.context_expander = ContextExpander(db) 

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

        context = await self.build_context_from_rows(
            chunk_rows + symbol_rows,
        )        
        
        return RetrievalResponse(
            context=context,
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

    
    @measure_time("RetrievalService.build_context_from_rows")
    async def build_context_from_rows(
        self,
        rows: list,
    ) -> RetrievedContext:
        """
        Converts database rows into SearchResults, performs context expansion,
        and builds the final RetrievedContext.
        """

        results: list[SearchResult] = []

        seen: set[int] = set()

        for row in rows:

            chunk_id = (
                row.chunk_id
                if hasattr(row, "chunk_id")
                else row.id
            )

            if chunk_id in seen:
                continue

            seen.add(chunk_id)

            results.append(
                SearchResult(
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
            )

        expanded_results = await self.context_expander.expand(
            results,
        )

        context = self.context_builder.build(
            expanded_results,
        )

        return context