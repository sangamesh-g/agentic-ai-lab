from components.retrieval.schemas import SearchResult


def to_search_results(
    rows: list,
) -> list[SearchResult]:
    """
    Convert database rows into SearchResult objects.
    """

    results: list[SearchResult] = []

    for row in rows:

        chunk_id = (
            row.chunk_id
            if hasattr(row, "chunk_id")
            else row.id
        )

        results.append(
            SearchResult(
                chunk_id=chunk_id,
                repository_id=row.repository_id,
                document_id=row.document_id,
                content=row.content,
                file_path=row.file_path,
                qualified_name=row.qualified_name,
                chunk_type=row.chunk_type,
                start_line=row.start_line,
                end_line=row.end_line,
            )
        )

    return results