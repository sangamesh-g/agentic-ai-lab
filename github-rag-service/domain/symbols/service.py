from db.models.symbol import (
    Symbol,
    SymbolType,
)

from domain.symbols.repository import (
    SymbolRepository,
)
from sqlalchemy.ext.asyncio import AsyncSession

class SymbolService:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.symbol_repository = (
            SymbolRepository(db)
        )

    async def create_symbols(
        self,
        repository_id: int,
        document_id: int,
        parsed_symbols: list,
        chunk_map: dict[str, int],
    ):

        symbols = []

        for item in parsed_symbols:

            chunk_id = chunk_map.get(
                item.qualified_name
            )

            # here if symbols like import,individual variables have none....so they are skipped
            if chunk_id is None:
                chunk_id = chunk_map["__module__"]

            symbols.append(
                Symbol(
                    repository_id=repository_id,
                    document_id=document_id,
                    chunk_id=chunk_id,
                    symbol_name=item.symbol_name,
                    symbol_type=SymbolType(
                        item.symbol_type
                    ),
                    parent_qualified_name=(
                        item.parent_qualified_name
                    ),
                    qualified_name=(
                        item.qualified_name
                    ),
                    signature=item.signature,
                    start_line=item.start_line,
                    end_line=item.end_line,
                )
            )

        await self.symbol_repository.bulk_create(
            symbols
        )

        return len(symbols)

    async def replace_document_symbols(
        self,
        repository_id: int,
        document_id: int,
        parsed_symbols: list,
        chunk_map: dict[str, int],
    ):

        await self.symbol_repository\
            .delete_document_symbols(
                document_id
            )

        return await self.create_symbols(
            repository_id=repository_id,
            document_id=document_id,
            parsed_symbols=parsed_symbols,
            chunk_map=chunk_map,
        )