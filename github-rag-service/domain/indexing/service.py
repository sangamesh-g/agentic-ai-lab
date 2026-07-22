from pathlib import Path

from db.models.ingestion.document import Document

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
    ):

        await self.chunk_service\
            .chunk_repository\
            .delete_document_chunks(
                document.id,
            )

        (
            parsed_chunks,
            parsed_symbols,
            chunk_map,
        ) = await self.chunk_service\
            .create_chunks(
                repository_id=repository_id,
                document_id=document.id,
                code=content,
                language=document.language,
            )

        if not parsed_chunks:
            return {
                "chunks": 0,
                "symbols": 0,
            }

        await self.symbol_service\
            .create_symbols(
                repository_id=repository_id,
                document_id=document.id,
                parsed_symbols=parsed_symbols,
                chunk_map=chunk_map,
            )
        
        await self.symbol_service.symbol_repository.db.flush()

        return {
            "chunks": len(parsed_chunks),
            "symbols": len(parsed_symbols),
        }
