from pydantic import BaseModel


class RagasMetrics(BaseModel):

    answer_relevancy: float | None = None
    # Does this answer address the user's question?"

    faithfulness: float | None = None
    # Is the answer supported by the retrieved context?

    context_precision: float | None = None
    # Did the retriever return mostly relevant context?

    context_recall: float | None = None
    # Did the retriever return all the necessary context?

    answer_correctness: float | None = None
    # Is the answer factually correct compared to the reference answer?

    noise_sensitivity: float | None = None
    # Is the answer affected by irrelevant/noisy context?

    semantic_similarity: float | None = None
    # How semantically similar is the answer to the reference?

    retrieved_context_completeness: float | None = None
    # Do retrieved chunks contain enough information?


class RetrievalMetrics(BaseModel):

    context_relevance: float | None = None
    # Are retrieved chunks relevant to the question?

    ranking_quality: float | None = None
    # Are the most useful chunks near the top?

    redundancy: float | None = None
    # How much duplicated / repeated information?

    noise_ratio: float | None = None
    # Percentage of irrelevant chunks

class EvaluationMetrics(BaseModel):

    ragas: RagasMetrics

    retrieval: RetrievalMetrics


# In RAGAS, reference answer = ground truth.
# Answer Relevancy → Did the model answer the user's question? 🎯
# Faithfulness → Is the answer supported by the retrieved context? 📖
# Context Precision → Did the retriever return mostly relevant context? 🎯
# Context Recall → Did the retriever return all the necessary context? 📚
# Answer Correctness → Did the model answer the question correctly? ✅
# Noise Sensitivity → Is the answer affected by irrelevant/noisy context? 🚫
# Semantic Similarity → How semantically similar is the answer to the reference? 🔍
