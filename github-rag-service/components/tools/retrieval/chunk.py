from langchain_core.tools import tool
from sqlalchemy.ext.asyncio import AsyncSession

from components.retrieval.schemas import SearchResult
from components.utils.SearchResultMapper import to_search_results
from domain.search.full_text_repository import FullTextSearchRepository


def create_chunk_retrieval_tool(
    db: AsyncSession,
):

    repository = FullTextSearchRepository(db)

    @tool
    async def chunk_retrieval(
        repository_id: int,
        chunks: list[str],
    ) -> list[SearchResult]:
        """
        Retrieve code chunks by qualified names.
        """

        rows = await repository.search_chunks(
            repository_id=repository_id,
            qualified_names=chunks,
        )

        return to_search_results(rows)

    return chunk_retrieval