from db.models.chunk import Chunk

from domain.parsing.python_parser import (
    PythonParser,
)

from domain.chunks.repository import (
    ChunkRepository,
)
from sqlalchemy.ext.asyncio import AsyncSession

class ChunkService:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.chunk_repository = (
            ChunkRepository(db)
        )

    async def create_python_chunks(
        self,
        repository_id: int,
        document_id: int,
        code: str,
    ):

        parser = PythonParser()

        parsed_chunks, parsed_symbols = (
            parser.extract_chunks_and_symbols(
                code
            )
        )

        chunks = []

        for index, item in enumerate(
            parsed_chunks
        ):

            chunks.append(
                Chunk(
                    repository_id=repository_id,
                    document_id=document_id,
                    chunk_index=index,
                    chunk_type=item.chunk_type,
                    symbol_name=item.symbol_name,
                    parent_qualified_name=(
                        item.parent_qualified_name
                    ),
                    start_line=item.start_line,
                    end_line=item.end_line,
                    content=item.content,
                )
            )

        chunks = (
            await self.chunk_repository
            .bulk_create(chunks)
        )

        chunk_map = {}

        for chunk in chunks:

            if chunk.chunk_type == "module":
                chunk_map["__module__"] = chunk.id
                continue

            key = (
                chunk.symbol_name
                if chunk.parent_qualified_name
                is None
                else
                f"{chunk.parent_qualified_name}.{chunk.symbol_name}"
            )

            chunk_map[key] = chunk.id

        return (
            parsed_symbols,
            chunk_map,
        )