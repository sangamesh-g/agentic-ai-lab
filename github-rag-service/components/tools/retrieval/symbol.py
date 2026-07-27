from langchain_core.tools import tool
from sqlalchemy.ext.asyncio import AsyncSession

from components.retrieval.schemas import SearchResult
from components.utils.SearchResultMapper import to_search_results
from domain.search.symbol_repository import SymbolSearchRepository


def create_symbol_retrieval_tool(
    db: AsyncSession,
):

    repository = SymbolSearchRepository(db)

    @tool
    async def symbol_retrieval(
        repository_id: int,
        symbols: list[str],
    ) -> list[SearchResult]:
        """
        Retrieve code chunks containing the given symbols.
        """

        rows = await repository.search_symbols(
            repository_id=repository_id,
            names=symbols,
        )

        return to_search_results(rows)

    return symbol_retrieval