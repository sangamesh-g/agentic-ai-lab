from domain.chunks.repository import ChunkRepository

from components.context.expansion.base import (
    BaseExpander,
)

from components.retrieval.schemas import (
    RetrievalScores,
    SearchResult,
)
from sqlalchemy.ext.asyncio import AsyncSession

class ParentExpander(BaseExpander):

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.chunk_repository = ChunkRepository(db)

    async def expand(
        self,
        results: list[SearchResult],
    ) -> list[SearchResult]:

        expanded: dict[int, SearchResult] = {
            result.chunk_id: result
            for result in results
        }

        for result in results:

            parents = await (
                self.chunk_repository
                .get_parent_chunks(
                    repository_id=result.repository_id,
                    document_id=result.document_id,
                    qualified_name=result.qualified_name,
                )
            )

            for chunk, file_path in parents:

                if chunk.id in expanded:
                    continue

                expanded[chunk.id] = SearchResult(

                    chunk_id=chunk.id,

                    repository_id=chunk.repository_id,

                    document_id=chunk.document_id,

                    scores=RetrievalScores(),

                    content=chunk.content,

                    file_path=file_path,

                    qualified_name=chunk.qualified_name,

                    chunk_type=chunk.chunk_type,

                    start_line=chunk.start_line,

                    end_line=chunk.end_line,

                )

        return sorted(
            expanded.values(),
            key=lambda result: (
                result.file_path,
                result.start_line,
            ),
        )