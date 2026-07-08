from collections import defaultdict

from components.context.schemas import (
    ContextChunk,
    RetrievedContext,
)

from components.retrieval.schemas import (
    SearchResult,
)


class ContextBuilder:

    def build(
        self,
        results: list[SearchResult],
    ) -> RetrievedContext:
        """
        Build an ordered context for the LLM.

        Pipeline

        1. Group by file
        2. Sort by line
        3. Merge overlapping chunks
        4. Convert into ContextChunk
        """

        grouped = self._group_by_file(
            results
        )

        merged: list[SearchResult] = []

        for chunks in grouped.values():

            chunks = self._sort_by_line(
                chunks
            )

            chunks = self._merge_chunks(
                chunks
            )

            merged.extend(
                chunks
            )

        merged.sort(
            key=lambda chunk: (
                chunk.file_path,
                chunk.start_line,
            )
        )

        return RetrievedContext(

            chunks=[

                ContextChunk(

                    repository_id=result.repository_id,

                    document_id=result.document_id,

                    chunk_id=result.chunk_id,

                    file_path=result.file_path,

                    qualified_name=result.qualified_name,

                    chunk_type=result.chunk_type,

                    start_line=result.start_line,

                    end_line=result.end_line,

                    content=result.content,

                )

                for result in merged

            ]

        )

    def _group_by_file(
        self,
        results: list[SearchResult],
    ) -> dict[str, list[SearchResult]]:

        grouped: dict[
            str,
            list[SearchResult],
        ] = defaultdict(list)

        for result in results:

            grouped[
                result.file_path
            ].append(result)

        return grouped

    def _sort_by_line(
        self,
        chunks: list[SearchResult],
    ) -> list[SearchResult]:

        return sorted(

            chunks,

            key=lambda chunk: (
                chunk.start_line,
                chunk.end_line,
            ),

        )

    def _merge_chunks(
        self,
        chunks: list[SearchResult],
    ) -> list[SearchResult]:

        if not chunks:
            return []

        merged = [
            chunks[0]
        ]

        for chunk in chunks[1:]:

            previous = merged[-1]

            #
            # Merge overlapping or nearby chunks.
            #
            if (
                chunk.start_line
                <= previous.end_line + 5
            ):

                previous.end_line = max(
                    previous.end_line,
                    chunk.end_line,
                )

                previous.content += (
                    "\n\n"
                    + chunk.content
                )

                previous.scores.merge(
                    chunk.scores
                )

                continue

            merged.append(
                chunk
            )

        return merged