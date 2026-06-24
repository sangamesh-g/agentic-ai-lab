from sqlalchemy import delete
from sqlalchemy import select

from sqlalchemy.ext.asyncio import AsyncSession

from db.models.symbol import Symbol


class SymbolRepository:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.db = db

    async def create(
        self,
        symbol: Symbol,
    ) -> Symbol:

        self.db.add(symbol)

        await self.db.flush()

        await self.db.refresh(symbol)

        return symbol

    async def bulk_create(
        self,
        symbols: list[Symbol],
    ) -> None:

        if not symbols:
            return []

        self.db.add_all(symbols)

        await self.db.flush()


    async def delete_document_symbols(
        self,
        document_id: int,
        commit: bool = True,
    ) -> None:

        await self.db.execute(
            delete(Symbol).where(
                Symbol.document_id == document_id
            )
        )

        if commit:
            await self.db.commit()
        else:
            await self.db.flush()

    async def get_by_id(
        self,
        symbol_id: int,
    ) -> Symbol | None:

        result = await self.db.execute(
            select(Symbol).where(
                Symbol.id == symbol_id
            )
        )

        return result.scalar_one_or_none()

    async def get_by_name(
        self,
        symbol_name: str,
    ) -> list[Symbol]:

        result = await self.db.execute(
            select(Symbol).where(
                Symbol.symbol_name == symbol_name
            )
        )

        return list(
            result.scalars().all()
        )

    # signature=UserService.login(username, password)
    async def get_by_signature(
        self,
        signature: str,
    ) -> list[Symbol]:

        result = await self.db.execute(
            select(Symbol).where(
                Symbol.signature == signature
            )
        )

        return list(
            result.scalars().all()
        )

    # qualified_name=UserService.login
    async def get_by_qualified_name(
        self,
        qualified_name: str,
    ) -> Symbol | None:

        result = await self.db.execute(
            select(Symbol).where(
                Symbol.qualified_name
                == qualified_name
            )
        )

        return result.scalar_one_or_none()

    async def get_by_parent_symbol(
        self,
        parent_symbol: str,
    ) -> list[Symbol]:

        result = await self.db.execute(
            select(Symbol).where(
                Symbol.parent_qualified_name
                == parent_symbol
            )
        )

        return list(
            result.scalars().all()
        )

    async def list_document_symbols(
        self,
        document_id: int,
    ) -> list[Symbol]:

        result = await self.db.execute(
            select(Symbol).where(
                Symbol.document_id == document_id
            )
        )

        return list(
            result.scalars().all()
        )

    async def list_repository_symbols(
        self,
        repository_id: int,
    ) -> list[Symbol]:

        result = await self.db.execute(
            select(Symbol).where(
                Symbol.repository_id
                == repository_id
            )
        )

        return list(
            result.scalars().all()
        )

    async def get_chunk_symbols(
        self,
        chunk_id: int,
    ) -> list[Symbol]:

        result = await self.db.execute(
            select(Symbol).where(
                Symbol.chunk_id == chunk_id
            )
        )

        return list(
            result.scalars().all()
        )