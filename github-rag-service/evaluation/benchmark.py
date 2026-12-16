from statistics import fmean
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, computed_field

from evaluation.evaluators.schemas import EvaluationMetrics
from evaluation.schemas import RagasMetrics


class BenchmarkCase(BaseModel):
    question: str = Field(min_length=1)
    ground_truth: str = Field(min_length=1)
    relevant_chunk_ids: set[int] | None = None


class BenchmarkRequest(BaseModel):
    repository_id: int
    top_k: int = Field(default=10, gt=0)
    cases: list[BenchmarkCase] = Field(min_length=1)


class BenchmarkResult(BaseModel):
    evaluation_id: UUID
    question: str
    ground_truth: str
    answer: str
    manual: EvaluationMetrics
    ragas: RagasMetrics


class ScoreComparison(BaseModel):
    manual_metric: str
    ragas_metric: str
    interpretation: str
    paired_cases: int
    manual_mean: float | None
    ragas_mean: float | None
    ragas_minus_manual: float | None


class MetricSummary(BaseModel):
    scored_cases: int
    mean: float | None


class BenchmarkSummary(BaseModel):
    manual: dict[str, MetricSummary]
    ragas: dict[str, MetricSummary]


def _summarize_metrics(
    records: list[dict[str, float | None]],
) -> dict[str, MetricSummary]:
    scores_by_metric: dict[str, list[float]] = {}
    for record in records:
        for metric, score in record.items():
            scores = scores_by_metric.setdefault(metric, [])
            if score is not None:
                scores.append(score)
    return {
        metric: MetricSummary(
            scored_cases=len(scores), mean=fmean(scores) if scores else None
        )
        for metric, scores in scores_by_metric.items()
    }


class BenchmarkResponse(BaseModel):
    benchmark_id: UUID = Field(default_factory=uuid4)
    model: str
    cases: list[BenchmarkResult]
    comparisons: list[ScoreComparison] = Field(
        description="Means over the same scored cases for each related pair. Each evaluator uses its own definition."
    )

    @computed_field
    @property
    def summary(self) -> BenchmarkSummary:
        """Means for every metric across the cases where its evaluator produced a score."""
        manual_records = [
            {
                f"{section}.{metric}": value
                for section in ("retrieval", "reranking", "context", "answer")
                for metric, value in getattr(case.manual, section).model_dump().items()
            }
            for case in self.cases
        ]
        return BenchmarkSummary(
            manual=_summarize_metrics(manual_records),
            ragas=_summarize_metrics([case.ragas.model_dump() for case in self.cases]),
        )


# Explicit pairings by scoring dimension. Retrieval rankings and other metrics
# specific to one evaluator remain available in the full per-case results.
METRIC_PAIRS = (
    (
        "context",
        "context_precision",
        "context_precision",
        "Manual counts useful chunks. Ragas also weights their order.",
    ),
    (
        "context",
        "context_recall",
        "context_recall",
        "Both estimate reference fact coverage using their own claim judgments.",
    ),
    (
        "context",
        "context_relevance",
        "context_relevance",
        "Both rate the relevance of the final context to the question.",
    ),
    (
        "answer",
        "faithfulness",
        "faithfulness",
        "Both estimate the share of supported answer claims using their own claim extraction.",
    ),
    (
        "answer",
        "groundedness",
        "response_groundedness",
        "Both assess support for the answer in the final context.",
    ),
    (
        "answer",
        "response_relevancy",
        "answer_relevancy",
        "Manual judges directness. Ragas compares the question to questions inferred from the answer.",
    ),
    (
        "answer",
        "correctness",
        "answer_accuracy",
        "Manual judges overall agreement with the reference. Ragas uses its answer accuracy rubric.",
    ),
    (
        "answer",
        "correctness",
        "answer_correctness",
        "Manual judges overall agreement. Ragas combines statement overlap and semantic similarity.",
    ),
    (
        "answer",
        "factual_correctness",
        "factual_correctness",
        "Manual scores verifiable claims. Ragas uses claim-level precision and recall in its default F1 mode.",
    ),
)


def compare_scores(results: list[BenchmarkResult]) -> list[ScoreComparison]:
    comparisons = []
    for section, manual_metric, ragas_metric, interpretation in METRIC_PAIRS:
        manual_scores = []
        ragas_scores = []
        for result in results:
            manual_score = getattr(getattr(result.manual, section), manual_metric)
            ragas_score = getattr(result.ragas, ragas_metric)
            if manual_score is not None and ragas_score is not None:
                manual_scores.append(manual_score)
                ragas_scores.append(ragas_score)
        manual_mean = fmean(manual_scores) if manual_scores else None
        ragas_mean = fmean(ragas_scores) if ragas_scores else None
        comparisons.append(
            ScoreComparison(
                manual_metric=f"{section}.{manual_metric}",
                ragas_metric=ragas_metric,
                interpretation=interpretation,
                paired_cases=len(manual_scores),
                manual_mean=manual_mean,
                ragas_mean=ragas_mean,
                ragas_minus_manual=ragas_mean - manual_mean if manual_scores else None,
            )
        )
    return comparisons
