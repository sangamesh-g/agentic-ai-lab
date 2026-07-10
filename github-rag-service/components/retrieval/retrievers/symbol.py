from components.retrieval.retrievers.base import (
    BaseRetriever,
)

from components.retrieval.schemas import (
    RetrievalRequest,
    RetrievalScores,
    SearchResult,
)

from domain.search.symbol_repository import (
    SymbolSearchRepository,
)
from sqlalchemy.ext.asyncio import AsyncSession
from utils.measure import measure_time
from components.query.lexical import extract_search_terms

class SymbolRetriever(BaseRetriever):

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.repository = SymbolSearchRepository(db)

    @measure_time("SymbolRetriever.retrieve")
    async def retrieve(
        self,
        request: RetrievalRequest,
    ) -> list[SearchResult]:
        
        terms = extract_search_terms(
            request.query,
        )

        rows = await self.repository.search(
            repository_ids=request.repository_ids,
            terms=terms,
            limit=request.top_k,
        )

        return [

            SearchResult(

                chunk_id=row.chunk_id,

                repository_id=row.repository_id,

                document_id=row.document_id,

                scores=RetrievalScores(symbol=float(row.rank)),

                content=row.content,

                file_path=row.file_path,

                qualified_name=row.qualified_name,

                chunk_type=row.chunk_type,

                start_line=row.start_line,

                end_line=row.end_line,

            )

            for row in rows

        ]