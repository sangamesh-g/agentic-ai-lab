import asyncio
import json
from math import log2
from unittest.mock import AsyncMock, Mock

import pytest

from components.context.schemas import ContextChunk, RetrievedContext
from components.retrieval.schemas import RetrievalResponse
from evaluation.evaluators.reranking import evaluate_reranking
from evaluation.evaluators.retrieval import evaluate_retrieval
from evaluation.prompt_builder import JudgeResult
from evaluation.runner import EvaluationRunner
from evaluation.schemas import EvaluationRequest, EvaluationResponse
from pipelines.hybrid.schemas import PipelineResult


@pytest.mark.parametrize("gold", [None, {2, 3, 9}])
def test_shared_judge_and_stage_rankings(tmp_path, monkeypatch, gold):
    monkeypatch.chdir(tmp_path)
    context = RetrievedContext(
        chunks=[
            ContextChunk(
                chunk_id=8,
                repository_id=1,
                document_id=1,
                file_path="notes",
                qualified_name=None,
                chunk_type="MODULE",
                start_line=1,
                end_line=1,
                content="blue",
            )
        ]
    )
    trace = RetrievalResponse(
        retrieved_chunk_ids=[1, 2, 3],
        reranked_chunk_ids=[3, 2],
        context=context,
        results=[],
    )
    result = PipelineResult(
        answer="blue and yellow", retrieval_results=[], context=context
    )
    llm = AsyncMock()
    llm.generate.return_value = JudgeResult(
        candidate_relevance=[False, True, True] if gold is None else [],
        useful_context_chunks=[True],
        supported_reference_facts=[True, False],
        claims=[
            {"claim": "blue", "supported": True, "correct": True},
            {"claim": "yellow", "supported": False, "correct": None},
        ],
        context={
            "context_relevance": 1,
            "context_completeness": 0.5,
            "context_noise": 0,
            "context_sufficiency": 0.5,
        },
        answer={
            "response_relevancy": 1,
            "groundedness": 0.5,
            "correctness": 0.5,
            "noise_sensitivity": 0,
            "quality_completeness": 0.5,
        },
    )
    request = EvaluationRequest(
        repository_id=1, question="Colors?", ground_truth="blue and green"
    )
    chunks = AsyncMock()
    chunks.get_chunk_contents.return_value = {3: "green", 1: "red", 2: "blue"}
    metrics = asyncio.run(
        EvaluationRunner(llm, chunks).evaluate(
            question="Colors?",
            ground_truth="blue and green",
            pipeline_result=result,
            retrieval=trace,
            top_k=2,
            relevant_chunk_ids=gold,
            evaluation_id=request.evaluation_id,
        )
    )
    response = EvaluationResponse(
        evaluation_id=request.evaluation_id, metrics=metrics, pipeline_result=result
    )
    record = json.loads((tmp_path / "logs/metrics.jsonl").read_text())
    assert record["evaluation_id"] == response.model_dump(mode="json")["evaluation_id"]
    assert (
        EvaluationRequest.model_validate(request.model_dump()).evaluation_id
        == request.evaluation_id
    )
    if gold is None:
        chunks.get_chunk_contents.assert_awaited_once_with([1, 2, 3])
    else:
        chunks.get_chunk_contents.assert_not_awaited()
    llm.generate.assert_awaited_once()
    assert llm.generate.await_args.kwargs["response_model"] is JudgeResult
    prompt = json.loads(llm.generate.await_args.kwargs["messages"][1].content)
    assert prompt["final_context"][0]["content"] == "blue"
    expected_candidates = ["red", {"context_index": 0}, "green"] if gold is None else []
    assert prompt["candidates"] == expected_candidates
    total = 2 if gold is None else 3
    assert metrics.retrieval.precision_at_k == 0.5
    assert metrics.retrieval.recall_at_k == 1 / total
    assert metrics.retrieval.mrr == 0.5
    assert metrics.retrieval.ndcg == pytest.approx(1 / (log2(3) + 1))
    assert metrics.reranking.precision_at_k == metrics.reranking.hit_rate_at_k == 1
    assert metrics.reranking.recall_at_k == 2 / total
    assert metrics.reranking.map == metrics.reranking.ndcg == metrics.reranking.mrr == 1
    assert metrics.context.context_precision == 1
    assert metrics.context.context_recall == 0.5
    assert metrics.answer.hallucination_rate == metrics.answer.faithfulness == 0.5
    assert metrics.answer.factual_correctness == 1


def test_short_duplicate_and_empty_rankings():
    metrics = evaluate_retrieval([3, 3], {3}, 4)
    assert metrics.precision_at_k == 0.25
    assert metrics.recall_at_k == 1
    assert set(evaluate_retrieval([], set(), 4).model_dump().values()) == {0}


def test_reranking_accepts_missing_scores_and_orders_zero_above_negative():
    from components.retrieval.rerankers.cross_encoder import CrossEncoderReranker
    from components.retrieval.schemas import SearchResult

    first = SearchResult.model_validate(
        {
            "chunk_id": 1,
            "repository_id": 1,
            "document_id": 1,
            "scores": None,
            "content": "first",
            "file_path": "notes",
            "chunk_type": "MODULE",
            "start_line": 1,
            "end_line": 1,
        }
    )
    second = first.model_copy(deep=True, update={"chunk_id": 2, "content": "second"})
    model = Mock()
    model.predict.return_value = [-1.0, 0.0]
    ranked = asyncio.run(
        CrossEncoderReranker(model).rerank("question", [first, second], 2)
    )
    assert [chunk.chunk_id for chunk in ranked] == [2, 1]


@pytest.mark.parametrize("missing_results", [True, False])
def test_retrieval_rebuilds_incomplete_cache_entries(monkeypatch, missing_results):
    from components.retrieval.schemas import RetrievalRequest
    from components.retrieval.service import RetrievalService
    from core.state import state

    context = RetrievedContext(chunks=[])
    cached = RetrievalResponse(
        context=context,
        retrieved_chunk_ids=[],
        reranked_chunk_ids=[] if missing_results else None,
        results=None if missing_results else [],
    )
    cache = AsyncMock()
    cache.get_retrieval.return_value = cached
    monkeypatch.setattr(state, "cache", cache)
    service = object.__new__(RetrievalService)
    service.retriever = AsyncMock()
    service.retriever.retrieve.return_value = []
    service.reranker = AsyncMock()
    service.reranker.rerank.return_value = []
    service.context_expander = AsyncMock()
    service.context_expander.expand.return_value = []
    service.context_builder = Mock()
    service.context_builder.build.return_value = context
    request = RetrievalRequest(repository_id=1, query="question")
    result = asyncio.run(service.retrieve(request))
    service.retriever.retrieve.assert_awaited_once_with(request)
    assert result.results == result.reranked_chunk_ids == []
    cache.set_retrieval.assert_awaited_once()


def test_class_expansion_keeps_evidence_in_its_source_document():
    from components.context.expander import ContextExpander
    from components.retrieval.schemas import SearchResult
    from db.models import ChunkType

    first = SearchResult(
        chunk_id=1,
        repository_id=1,
        document_id=1,
        content="class Service:",
        file_path="a.py",
        qualified_name="Service",
        chunk_type=ChunkType.CLASS,
        start_line=1,
        end_line=1,
    )
    second = first.model_copy(
        update={"chunk_id": 2, "document_id": 2, "file_path": "b.py"}
    )
    expander = ContextExpander(Mock())
    expander.chunk_repository = AsyncMock()
    expander.chunk_repository.get_classes_methods.side_effect = [
        {"Service": [Mock(content="def a(self): ...", end_line=2)]},
        {"Service": [Mock(content="def b(self): ...", end_line=2)]},
    ]
    expanded = asyncio.run(expander.expand([first, second]))
    assert [chunk.content.splitlines()[-1] for chunk in expanded] == [
        "def a(self): ...",
        "def b(self): ...",
    ]


def test_reordering_the_same_chunks_changes_first_relevant_rank():
    relevant_chunk_ids = {42}
    retrieval = evaluate_retrieval([11, 25, 42], relevant_chunk_ids, top_k=3)
    reranking = evaluate_reranking([42, 11, 25], relevant_chunk_ids, top_k=3)

    assert retrieval.precision_at_k == reranking.precision_at_k == 1 / 3
    assert retrieval.recall_at_k == reranking.recall_at_k == 1
    assert retrieval.mrr == 1 / 3
    assert reranking.mrr == 1
    assert retrieval.ndcg < reranking.ndcg
