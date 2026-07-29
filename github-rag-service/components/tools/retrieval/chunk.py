from langchain_core.tools import tool
from sqlalchemy.ext.asyncio import AsyncSession

from components.retrieval.schemas import SearchResult
from components.utils.SearchResultMapper import to_search_results
from domain.search.full_text_repository import FullTextSearchRepository
from components.tools.retrieval.schemas import ChunkLookupRequest

def create_chunk_retrieval_tool(
    db: AsyncSession,
):

    repository = FullTextSearchRepository(db)

    @tool
    async def chunk_retrieval(
        repository_id: int,
        chunks: list[ChunkLookupRequest],
    ) -> list[SearchResult]:
        """
        Retrieve implementation code chunks.(class,functions,class methods,module,global)

        Use when additional code context is needed. Supports lookup by id,
        qualified name, file path, or qualified name within a file.
        """

        rows = await repository.search_chunks(
            repository_id=repository_id,
            qualified_names=[chunk.qualified_name for chunk in chunks],
        )

        return to_search_results(rows)

    return chunk_retrieval