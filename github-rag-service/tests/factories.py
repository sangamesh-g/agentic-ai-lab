from unittest.mock import MagicMock

from components.context.schemas import ContextChunk, RetrievedContext
from components.retrieval.schemas import SearchResult
from pipelines.schemas import PipelineResult


def make_search_result():

    return SearchResult(
        chunk_id=1,
        repository_id=1,
        document_id=1,
        file_path="main.py",
        qualified_name="main",
        chunk_type="FUNCTION",
        content="def main(): pass",
        start_line=1,
        end_line=2,
        scores={},
    )


def make_context():

    return RetrievedContext(
        chunks=[
            ContextChunk(
                file_path="main.py",
                start_line=1,
                end_line=2,
                content="def main(): pass",
            )
        ]
    )


def make_pipeline_result():

    context = make_context()

    return PipelineResult(
        answer="MongoDB stores BSON.",
        context=context,
        retrieval_results=[make_search_result()],
        response_time=0.4,
        retrieval_time=0.2,
        llm_time=0.2,
    )