from pathlib import Path

from db.models.document import Document

from domain.chunks.service import (
    ChunkService,
)

from domain.symbols.service import (
    SymbolService,
)
from sqlalchemy.ext.asyncio import AsyncSession

class IndexingService:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.chunk_service = (
            ChunkService(db)
        )

        self.symbol_service = (
            SymbolService(db)
        )

    async def index_document(
        self,
        repository_id: int,
        document: Document,
        content: str,
        commit: bool = True,
    ):

        await self.chunk_service\
            .chunk_repository\
            .delete_document_chunks(
                document.id,
                commit=commit,
            )

        (
            parsed_symbols,
            chunk_map,
        ) = await self.chunk_service\
            .create_python_chunks(
                repository_id=repository_id,
                document_id=document.id,
                code=content,
            )

        await self.symbol_service\
            .create_symbols(
                repository_id=repository_id,
                document_id=document.id,
                parsed_symbols=parsed_symbols,
                chunk_map=chunk_map,
            )
        
        await self.symbol_service.symbol_repository.db.flush()

        return {
            "symbols": len(
                parsed_symbols
            ),
            "chunks":len(
                chunk_map
            )
        }