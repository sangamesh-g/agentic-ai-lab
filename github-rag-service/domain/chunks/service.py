from db.models.ingestion.chunk import Chunk
from core.state import state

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

    async def create_chunks(
        self,
        repository_id: int,
        document_id: int,
        code: str,
        language: str,
    ):
        parsed_chunks, parsed_symbols = (
            state.code_parser.parse(
                code=code,
                extension=self._language_extension(
                    language,
                ),
            )
        )

        chunks = []

        for index, item in enumerate(
            parsed_chunks
        ):
            name = item.qualified_name.rsplit(
                ".",
                1,
            )[-1]

            chunks.append(
                Chunk(
                    repository_id=repository_id,
                    document_id=document_id,
                    chunk_index=index,
                    chunk_type=item.chunk_type,
                    name=name[:255],
                    qualified_name=(
                        item.qualified_name[:255]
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
            if chunk.qualified_name:
                chunk_map[
                    chunk.qualified_name
                ] = chunk.id

        return (
            parsed_chunks,
            parsed_symbols,
            chunk_map,
        )

    @staticmethod
    def _language_extension(
        language: str,
    ) -> str:
        normalized = language.lower()

        if normalized in (
            "python",
            "py",
        ):
            return ".py"

        return f"{normalized}"
