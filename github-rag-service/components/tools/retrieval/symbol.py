from langchain_core.tools import tool
from sqlalchemy.ext.asyncio import AsyncSession

from components.retrieval.schemas import SearchResult
from components.tools.retrieval.schemas import SymbolLookupRequest
from components.utils.SearchResultMapper import to_search_results
from domain.search.symbol_repository import SymbolSearchRepository


def create_symbol_retrieval_tool(
    db: AsyncSession,
):

    repository = SymbolSearchRepository(db)

    @tool
    async def symbol_retrieval(
        repository_id: int,
        symbols: list[SymbolLookupRequest],
    ) -> list[SearchResult]:
        """
        Retrieve symbols and their containing code chunks.

        Use this tool when you need information about specific classes,
        functions, methods, variables, or constants.

        Lookup options: id,qualified_name,file_path,qualified_name + file_path
        """

        rows = await repository.search_symbols(
            repository_id=repository_id,
            requests=symbols,
        )

        return to_search_results(rows)

    return symbol_retrieval
