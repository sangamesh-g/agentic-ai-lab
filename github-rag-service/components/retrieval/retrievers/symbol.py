from components.retrieval.retrievers.base import (
    BaseRetriever,
)

from components.retrieval.schemas import (
    RetrievalRequest,
    RetrieverType,
    SearchResult,
)

from domain.search.symbol_repository import (
    SymbolSearchRepository,
)
from sqlalchemy.ext.asyncio import AsyncSession

class SymbolRetriever(BaseRetriever):

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.repository = SymbolSearchRepository(db)

    async def retrieve(
        self,
        request: RetrievalRequest,
    ) -> list[SearchResult]:

        rows = await self.repository.search(
            repository_ids=request.repository_ids,
            query=request.query,
            limit=request.top_k,
        )

        return [

            SearchResult(

                chunk_id=row.chunk_id,

                repository_id=row.repository_id,

                document_id=row.document_id,

                score=float(row.rank),

                retriever=RetrieverType.SYMBOL,

                content=row.content,

                file_path=row.file_path,

                qualified_name=row.qualified_name,

                chunk_type=row.chunk_type,

                start_line=row.start_line,

                end_line=row.end_line,

            )

            for row in rows

        ]