import asyncio
import json
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from components.retrieval.schemas import RetrievalResponse
from evaluation.evaluators.answer import evaluate_answer
from evaluation.evaluators.context import evaluate_context
from evaluation.evaluators.reranking import evaluate_reranking
from evaluation.evaluators.retrieval import evaluate_retrieval
from evaluation.evaluators.schemas import EvaluationMetrics
from evaluation.prompt_builder import JudgeResult, judge_messages
from pipelines.hybrid.schemas import PipelineResult
from utils.measure import measure_time

if TYPE_CHECKING:
    from core.llm import LLMService
    from domain.chunks.repository import ChunkRepository


def _log_metrics(
    evaluation_id: UUID, metrics: EvaluationMetrics, evaluator: str
) -> None:
    path = Path("logs/metrics.jsonl")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        record = {
            "evaluation_id": str(evaluation_id),
            "evaluator": evaluator,
            **metrics.model_dump(mode="json"),
        }
        stream.write(json.dumps(record) + "\n")


class EvaluationRunner:
    evaluator_name = "manual"

    def __init__(self, llm: "LLMService", chunks: "ChunkRepository"):
        self._llm = llm
        self._chunks = chunks

    async def _judge(
        self,
        question: str,
        ground_truth: str,
        pipeline_result: PipelineResult,
        candidate_texts: list[str],
    ) -> JudgeResult:
        return await self._llm.generate(
            messages=judge_messages(
                question, ground_truth, pipeline_result, candidate_texts
            ),
            response_model=JudgeResult,
            temperature=0.0,
        )

    @measure_time("evaluation_runner.evaluate")
    async def evaluate(
        self,
        *,
        question: str,
        ground_truth: str,
        pipeline_result: PipelineResult,
        retrieval: RetrievalResponse,
        top_k: int,
        relevant_chunk_ids: set[int] | None = None,
        evaluation_id: UUID | None = None,
    ) -> EvaluationMetrics:
        if top_k < 1:
            raise ValueError("top_k must be positive")
        retrieved_chunk_ids = retrieval.retrieved_chunk_ids
        reranked_chunk_ids = retrieval.reranked_chunk_ids
        if retrieved_chunk_ids is None or reranked_chunk_ids is None:
            raise ValueError("Evaluation requires the retrieval and reranking orders")
        if not set(reranked_chunk_ids).issubset(retrieved_chunk_ids):
            raise ValueError("Reranked chunks must come from the retrieval candidates")

        # Only unlabeled requests need the original candidate content for the judge.
        candidate_ids_to_judge = []
        candidate_texts_to_judge = []
        if relevant_chunk_ids is None:
            candidate_ids_to_judge = list(dict.fromkeys(retrieved_chunk_ids))
            content_by_id = await self._chunks.get_chunk_contents(
                candidate_ids_to_judge
            )
            missing_ids = set(candidate_ids_to_judge).difference(content_by_id)
            if missing_ids:
                raise ValueError(
                    f"Missing original content for retrieved chunks {sorted(missing_ids)}"
                )
            candidate_texts_to_judge = [
                content_by_id[chunk_id] for chunk_id in candidate_ids_to_judge
            ]

        judge_result = await self._judge(
            question,
            ground_truth,
            pipeline_result,
            candidate_texts_to_judge,
        )
        if len(judge_result.useful_context_chunks) != len(
            pipeline_result.context.chunks
        ):
            raise ValueError("Expected one usefulness verdict per final context chunk")

        relevance_source = "reference_ids"
        if relevant_chunk_ids is None:
            relevance_source = "judged_candidate_pool"
            relevant_chunk_ids = set()
            for chunk_id, is_relevant in zip(
                candidate_ids_to_judge, judge_result.candidate_relevance, strict=True
            ):
                if is_relevant:
                    relevant_chunk_ids.add(chunk_id)

        metrics = EvaluationMetrics(
            top_k=top_k,
            relevance_source=relevance_source,
            retrieval=evaluate_retrieval(
                retrieved_chunk_ids, relevant_chunk_ids, top_k
            ),
            reranking=evaluate_reranking(reranked_chunk_ids, relevant_chunk_ids, top_k),
            context=evaluate_context(
                judge_result.context,
                judge_result.useful_context_chunks,
                judge_result.supported_reference_facts,
            ),
            answer=evaluate_answer(judge_result.answer, judge_result.claims),
        )
        await asyncio.to_thread(
            _log_metrics, evaluation_id or uuid4(), metrics, self.evaluator_name
        )
        return metrics
