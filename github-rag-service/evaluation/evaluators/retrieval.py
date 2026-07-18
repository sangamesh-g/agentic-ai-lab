import json
import logging
from itertools import combinations

import numpy as np

from core.llm import LLMService
from evaluation.embeddings import EmbeddingService
from evaluation.prompt_builder import EvaluationPromptBuilder
from evaluation.evaluators.schemas import RetrievalMetrics
from pipelines.schemas import PipelineResult
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)


class RetrievalEvaluator:

    def __init__(
        self,
        llm: LLMService,
        embedding_model:SentenceTransformer,
    ):
        self._llm = llm
        self._embedding = EmbeddingService(embedding_model),
        self._prompt_builder = EvaluationPromptBuilder()

    async def evaluate(
        self,
        *,
        question: str,
        ground_truth: str,
        pipeline_result: PipelineResult,
    ) -> RetrievalMetrics:

        chunks = [
            chunk.content
            for chunk in pipeline_result.context.chunks
        ]

        if not chunks:

            return RetrievalMetrics()

        similarities = self._embedding.batch_similarity(
            question,
            chunks,
        )

        context_relevance = self._context_relevance(
            similarities,
        )

        ranking_quality = self._ranking_quality(
            similarities,
        )

        redundancy = self._redundancy(
            chunks,
        )

        noise_ratio = self._noise_ratio(
            similarities,
        )

        context_completeness = await self._context_completeness(
            question=question,
            ground_truth=ground_truth,
            pipeline_result=pipeline_result,
        )

        return RetrievalMetrics(
            context_relevance=context_relevance,
            context_completeness=context_completeness,
            ranking_quality=ranking_quality,
            redundancy=redundancy,
            noise_ratio=noise_ratio,
        )

    def _context_relevance(
        self,
        similarities: list[float],
    ) -> float:

        weights = [
            1 / (index + 1)
            for index in range(len(similarities))
        ]

        weighted = sum(
            similarity * weight
            for similarity, weight in zip(similarities, weights)
        )

        return weighted / sum(weights)

    # nDCG@k or MRR can be used here
    def _ranking_quality(
        self,
        similarities: list[float],
    ) -> float:

        expected = np.argsort(similarities)[::-1]

        actual = np.arange(len(similarities))

        distance = np.abs(expected - actual).sum()

        max_distance = len(similarities) ** 2

        return max(
            0.0,
            1.0 - (distance / max_distance),
        )

    def _noise_ratio(
        self,
        similarities: list[float],
        threshold: float = 0.35,
    ) -> float:

        noise = sum(
            similarity < threshold
            for similarity in similarities
        )

        return noise / len(similarities)

    def _redundancy(
        self,
        chunks: list[str],
    ) -> float:

        if len(chunks) <= 1:

            return 0.0

        embeddings = self._embedding.embed(
            chunks,
        )

        similarities = []

        for i, j in combinations(
            range(len(embeddings)),
            2,
        ):

            similarities.append(
                self._embedding.cosine(
                    embeddings[i],
                    embeddings[j],
                )
            )

        duplicate_pairs = sum(
            similarity > 0.90
            for similarity in similarities
        )

        return duplicate_pairs / len(similarities)

    async def _context_completeness(
        self,
        *,
        question: str,
        ground_truth: str,
        pipeline_result: PipelineResult,
    ) -> float:

        messages = self._prompt_builder.build_context_completeness(
            question=question,
            ground_truth=ground_truth,
            pipeline_result=pipeline_result,
        )

        response = await self._llm.generate(
            messages=messages,
            temperature=0.0,
        )

        try:

            data = json.loads(response)

            return float(
                data["context_completeness"]
            )

        except Exception:

            logger.exception(
                "Failed parsing context completeness."
            )

            return 0.0