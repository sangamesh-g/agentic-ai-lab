import json
import logging

from evaluation.embeddings import EmbeddingService
from evaluation.prompt_builder import EvaluationPromptBuilder
from evaluation.schemas import RagasMetrics
from pipelines.rag.schemas import PipelineResult
from core.llm import LLMService

logger = logging.getLogger(__name__)


class RagasEvaluator:

    def __init__(
        self,
        llm: LLMService,
        embedding_service: EmbeddingService,
    ):
        self._llm = llm
        self._embedding = embedding_service
        self._prompt_builder = EvaluationPromptBuilder()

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

        response = await self._llm.generate(
            messages=messages,
            temperature=0.0,
        )

        metrics = self._parse_response(response)

        metrics.semantic_similarity = semantic_similarity

        return metrics

    @staticmethod
    def _parse_response(
        response: str,
    ) -> RagasMetrics:

        try:

            data = json.loads(response)

            return RagasMetrics.model_validate(data)

        except Exception as exc:

            logger.exception(
                "Failed to parse evaluation response."
            )

            raise ValueError(
                f"Invalid evaluation response:\n{response}"
            ) from exc