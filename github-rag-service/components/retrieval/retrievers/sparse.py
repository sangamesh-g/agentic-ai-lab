from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
)

from components.query.lexical import extract_search_terms
from components.retrieval.retrievers.base import BaseRetriever
from components.retrieval.schemas import (
    RetrievalRequest,
    RetrievalScores,
    SearchResult,
)
from domain.search.full_text_repository import FullTextSearchRepository
from utils.measure import measure_time


class SparseRetriever(BaseRetriever):

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
    ):
        self._session_factory = session_factory

    @measure_time("SparseRetriever.retrieve")
    async def retrieve(
        self,
        request: RetrievalRequest,
    ) -> list[SearchResult]:

        async with self._session_factory() as db:

            repository = FullTextSearchRepository(db)

            terms = extract_search_terms(
                request.query,
            )

            rows = await repository.search(
                repository_id=request.repository_id,
                terms=terms,
                limit=request.top_k,
            )

            return [
                SearchResult(
                    chunk_id=row.id,
                    repository_id=row.repository_id,
                    document_id=row.document_id,
                    scores=RetrievalScores(
                        sparse=float(row.rank),
                    ),
                    content=row.content,
                    file_path=row.file_path,
                    qualified_name=row.qualified_name,
                    chunk_type=row.chunk_type,
                    start_line=row.start_line,
                    end_line=row.end_line,
                )
                for row in rows
            ]