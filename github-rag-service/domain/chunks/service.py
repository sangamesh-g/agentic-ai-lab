from db.models.chunk import Chunk

from domain.parsing.python_parser import (
    PythonParser,
)

from domain.chunks.repository import (
    ChunkRepository,
)


class ChunkService:

    def __init__(
        self,
        chunk_repository: ChunkRepository,
    ):
        self.chunk_repository = (
            chunk_repository
        )

    async def create_python_chunks(
        self,
        document_id: int,
        code: str,
    ):

        parser = PythonParser()

        parsed_chunks = parser.extract_chunks(
            code
        )

        chunks = []

        for index, item in enumerate(
            parsed_chunks
        ):

            chunks.append(
                Chunk(
                    document_id=document_id,
                    chunk_index=index,
                    chunk_type=item.chunk_type,
                    symbol_name=item.symbol_name,
                    start_line=item.start_line,
                    end_line=item.end_line,
                    content=item.content,
                )
            )

        await self.chunk_repository.bulk_create(
            chunks
        )

        return len(chunks)