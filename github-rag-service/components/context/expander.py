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

            content = result.content

            end_line = result.end_line

            for method in methods:

                content += "\n\n"
                content += method.content

                end_line = max(
                    end_line,
                    method.end_line,
                )

            expanded.append(

                result.model_copy(

                    update={

                        "content": content,

                        "end_line": end_line,

                    }

                )

            )

        return expanded