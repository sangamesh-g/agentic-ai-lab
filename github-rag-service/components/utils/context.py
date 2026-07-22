from components.context.schemas import (
    ContextChunk,
    RetrievedContext,
)


def merge_contexts(
    *contexts: RetrievedContext,
) -> RetrievedContext:
    """
    Merge any number of RetrievedContext objects.

    - Deduplicates by chunk_id.
    - Preserves insertion order.
    """

    chunks: dict[int, ContextChunk] = {}

    for context in contexts:

        for chunk in context.chunks:

            chunks.setdefault(
                chunk.chunk_id,
                chunk,
            )

    return RetrievedContext(
        chunks=list(chunks.values()),
    )