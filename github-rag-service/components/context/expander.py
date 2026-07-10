from sqlalchemy.ext.asyncio import AsyncSession

from domain.chunks.models import ChunkType
from domain.chunks.repository import ChunkRepository

from components.retrieval.schemas import SearchResult


class ContextExpander:

    def __init__(
        self,
        db: AsyncSession,
    ):

        self.chunk_repository = ChunkRepository(db)

    async def expand(
        self,
        results: list[SearchResult],
    ) -> list[SearchResult]:
        """
        Expand retrieved chunks before context construction.

        Current expansion:
            - CLASS -> append all class methods.

        Future:
            - Import expansion
            - Function call expansion
            - Dependency expansion
            - Parent class expansion
        """

        expanded: list[SearchResult] = []

        for result in results:

            if result.chunk_type != ChunkType.CLASS:

                expanded.append(result)

                continue

            methods = await (
                self.chunk_repository.get_class_methods(
                    document_id=result.document_id,
                    qualified_name=result.qualified_name,
                )
            )

            if not methods:

                expanded.append(result)

                continue

            #
            # Never rely on repository ordering.
            #
            methods.sort(
                key=lambda chunk: (
                    chunk.start_line,
                    chunk.end_line,
                )
            )

            parts = [result.content]

            parts.extend(
                method.content
                for method in methods
            )

            expanded.append(

                result.model_copy(

                    update={

                        "content": "\n\n".join(parts),

                        "end_line": max(
                            result.end_line,
                            methods[-1].end_line,
                        ),

                    }

                )

            )

        return expanded