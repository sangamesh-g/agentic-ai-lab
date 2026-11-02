import asyncio

from sentence_transformers import SentenceTransformer

from core.llm import LLMService
from evaluation.evaluators.ragas import RagasEvaluator
from evaluation.evaluators.retrieval import RetrievalEvaluator
from evaluation.evaluators.schemas import EvaluationMetrics
from pipelines.hybrid.schemas import PipelineResult
from utils.measure import measure_time


class EvaluationRunner:
    def __init__(
        self,
        llm: LLMService,
        embedding_model: SentenceTransformer,
    ):

        self._ragas = RagasEvaluator(
            llm=llm,
            embedding_model=embedding_model,
        )

        self._retrieval = RetrievalEvaluator(
            llm=llm,
            embedding_model=embedding_model,
        )

    @measure_time("evaluation_runner.evaluate")
    async def evaluate(
        self,
        *,
        question: str,
        ground_truth: str,
        pipeline_result: PipelineResult,
    ) -> EvaluationMetrics:

        ragas, retrieval = await asyncio.gather(
            self._ragas.evaluate(
                question=question,
                ground_truth=ground_truth,
                pipeline_result=pipeline_result,
            ),
            self._retrieval.evaluate(
                question=question,
                ground_truth=ground_truth,
                pipeline_result=pipeline_result,
            ),
        )

        return EvaluationMetrics(
            ragas=ragas,
            retrieval=retrieval,
        )
