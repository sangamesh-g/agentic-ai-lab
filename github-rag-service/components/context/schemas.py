from pydantic import BaseModel


class ContextChunk(BaseModel):

    repository_id: int

    document_id: int

    chunk_id: int

    file_path: str

    qualified_name: str | None

    chunk_type: str

    start_line: int

    end_line: int

    content: str


class RetrievedContext(BaseModel):

    chunks: list[ContextChunk]

from components.retrieval.schemas import SearchResult

class RetrievalResponse(BaseModel):
    context: RetrievedContext
    results: list[SearchResult]
