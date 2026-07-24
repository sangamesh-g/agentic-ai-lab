from sqlalchemy.ext.asyncio import AsyncSession

from db.models import ChunkType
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

        unique = {}

        for result in results:
            unique.setdefault(result.chunk_id, result)

        results = list(unique.values())

        class_results = [
            result
            for result in results
            if result.chunk_type == ChunkType.CLASS
        ]

        methods_by_class = (
            await self.chunk_repository.get_classes_methods(
                document_id=class_results[0].document_id
                if class_results
                else 0,
                class_names=[
                    result.qualified_name
                    for result in class_results
                ],
            )
        )

        expanded: list[SearchResult] = []

        for result in results:

            if result.chunk_type != ChunkType.CLASS:

                expanded.append(result)

                continue

            methods = methods_by_class.get(
                result.qualified_name,
                [],
            )

            if not methods:

                expanded.append(result)

                continue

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