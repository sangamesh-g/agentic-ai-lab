from typing import Annotated, Literal

from pydantic import BaseModel, Field

Score = Annotated[float, Field(ge=0, le=1)]


class RetrievalMetrics(BaseModel):
    """Per-question scores at the requested cutoff K, using binary relevance labels."""

    precision_at_k: Score = Field(
        description="Precision@K is the number of distinct relevant chunks in the first K positions divided by K."
    )
    recall_at_k: Score = Field(
        description="Recall@K is the share of all labeled relevant chunks found in the first K positions."
    )
    mrr: Score = Field(
        description="Mean Reciprocal Rank averages 1 / first relevant rank across questions, with zero for a miss within K."
    )
    ndcg: Score = Field(
        description="Normalized Discounted Cumulative Gain compares rank-discounted binary relevance at K with the best possible ordering."
    )


class RerankingMetrics(RetrievalMetrics):
    """The same four ranking measures after reranking, plus AP and hit rate at K."""

    map: Score = Field(
        description="Mean Average Precision averages per-question AP@K, the sum of precision at each relevant hit divided by min(K, relevant count)."
    )
    hit_rate_at_k: Score = Field(
        description="Hit Rate@K averages a binary outcome across questions: 1 for any relevant hit within K and 0 for a miss."
    )


class ContextAssessment(BaseModel):
    context_relevance: Score = Field(
        description="Context relevance measures how directly the final evidence addresses the question."
    )
    context_completeness: Score = Field(
        description="Context completeness measures coverage of every requested part, condition, and exception."
    )
    context_noise: Score = Field(
        description="Context noise estimates the proportion of final context content that distracts from the question."
    )
    context_sufficiency: Score = Field(
        description="Context sufficiency measures whether the final evidence alone supports a defensible answer."
    )


class ContextMetrics(ContextAssessment):
    context_precision: Score = Field(
        description="Context precision is the fraction of final chunks that supply at least one useful piece of evidence."
    )
    context_recall: Score = Field(
        description="Context recall is the fraction of distinct reference facts supported by the final chunks."
    )


class AnswerAssessment(BaseModel):
    response_relevancy: Score = Field(
        description="Response relevancy measures how directly the answer addresses what the user asked."
    )
    groundedness: Score = Field(
        description="Groundedness measures how precisely the answer's conclusions can be traced to specific evidence in the final context."
    )
    correctness: Score = Field(
        description="Correctness measures overall agreement with the reference, accounting for errors, contradictions, and omissions."
    )
    noise_sensitivity: Score = Field(
        description="Noise sensitivity estimates how much irrelevant context contributed to errors observed in this answer."
    )
    quality_completeness: Score = Field(
        description="Quality and completeness measure how clearly and fully the answer explains the requested details."
    )


class AnswerMetrics(AnswerAssessment):
    faithfulness: Score | None = Field(
        description="Faithfulness is the fraction of factual answer claims supported by the final context, or null when there are no claims."
    )
    factual_correctness: Score | None = Field(
        description="Factual correctness is the fraction of verifiable claims judged true, or null when no claim can be verified."
    )
    hallucination_rate: Score | None = Field(
        description="Hallucination rate is the fraction of factual claims unsupported by the final context, or null when there are no claims."
    )


class EvaluationMetrics(BaseModel):
    top_k: int
    relevance_source: Literal["reference_ids", "judged_candidate_pool"]
    retrieval: RetrievalMetrics
    reranking: RerankingMetrics
    context: ContextMetrics
    answer: AnswerMetrics

    
# In RAGAS, reference answer = ground truth.
# Answer Relevancy → Did the model answer the user's question? 🎯
# Faithfulness → Is the answer supported by the retrieved context? 📖
# Context Precision → Did the retriever return mostly relevant context? 🎯
# Context Recall → Did the retriever return all the necessary context? 📚
# Answer Correctness → Did the model answer the question correctly? ✅
# Noise Sensitivity → Is the answer affected by irrelevant/noisy context? 🚫
# Semantic Similarity → How semantically similar is the answer to the reference? 🔍

