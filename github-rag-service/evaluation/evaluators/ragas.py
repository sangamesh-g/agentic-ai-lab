import asyncio
import json
import logging
from pathlib import Path

from sentence_transformers import SentenceTransformer

from core.llm import LLMService
from evaluation.embeddings import EmbeddingService
from evaluation.evaluators.schemas import RagasMetrics
from evaluation.prompt_builder import EvaluationPromptBuilder
from pipelines.hybrid.schemas import PipelineResult
from utils.measure import measure_time

logger = logging.getLogger(__name__)


def _append_jsonl(path: Path, record: dict) -> None:
    with path.open("a", encoding="utf-8") as file:
        json.dump(record, file, indent=2, ensure_ascii=False, default=str)
        file.write("\n")


class RagasEvaluator:
    def __init__(
        self,
        llm: LLMService,
        embedding_model: SentenceTransformer,
    ):
        self._llm = llm
        self._embedding = EmbeddingService(embedding_model)
        self._prompt_builder = EvaluationPromptBuilder()

    @measure_time("ragas_evaluator.evaluate")
    async def evaluate(
        self,
        *,
        question: str,
        ground_truth: str,
        pipeline_result: PipelineResult,
    ) -> RagasMetrics:

        semantic_similarity = self._embedding.semantic_similarity(
            pipeline_result.answer,
            ground_truth,
        )

        messages = self._prompt_builder.build(
            question=question,
            ground_truth=ground_truth,
            pipeline_result=pipeline_result,
        )

        print("ragas", messages)

        response = await self._llm.generate(
            messages=messages,
            temperature=0.0,
        )

        metrics = self._parse_response(response)

        metrics.semantic_similarity = semantic_similarity

        log_entry = {
            "type": "Ragas",
            "messages": messages,
            "response": response,
            "metrics": metrics,
        }

        output_file = Path("logs/metrics.jsonl")

        await asyncio.to_thread(_append_jsonl, output_file, log_entry)

        return metrics

    @staticmethod
    def _parse_response(
        response: str,
    ) -> RagasMetrics:

        try:
            data = json.loads(response)

            return RagasMetrics.model_validate(data)

        except Exception as exc:
            logger.exception("Failed to parse evaluation response.")

            raise ValueError(f"Invalid evaluation response:\n{response}") from exc
