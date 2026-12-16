import asyncio
from math import isfinite

from ragas.embeddings.base import BaseRagasEmbedding
from ragas.llms.base import InstructorBaseRagasLLM
from ragas.metrics.collections import (
    AnswerAccuracy,
    AnswerCorrectness,
    AnswerRelevancy,
    ContextPrecision,
    ContextRecall,
    ContextRelevance,
    FactualCorrectness,
    Faithfulness,
    NoiseSensitivity,
    ResponseGroundedness,
)

from components.context.schemas import RetrievedContext
from components.prompts.hybrid import HybridPromptBuilder
from core.llm import LLMService
from evaluation.schemas import RagasMetrics
from pipelines.hybrid.schemas import PipelineResult


class RagasJudge(InstructorBaseRagasLLM):
    def __init__(self, llm: LLMService):
        self.llm = llm

    async def agenerate(self, prompt, response_model):
        return await self.llm.generate_with_prompt(
            prompt=prompt,
            system_prompt=f"Evaluate the input using the {response_model.__name__} schema.",
            response_model=response_model,
        )

    def generate(self, prompt, response_model):
        return asyncio.run(self.agenerate(prompt, response_model))


class RagasEmbeddings(BaseRagasEmbedding):
    def __init__(self, embedding_model):
        super().__init__()
        self.embedding_model = embedding_model

    def embed_text(self, text, **kwargs):
        return self.embedding_model.encode(text).tolist()

    async def aembed_text(self, text, **kwargs):
        return await asyncio.to_thread(self.embed_text, text)

    async def aembed_texts(self, texts, **kwargs):
        vectors = await asyncio.to_thread(self.embedding_model.encode, texts)
        return vectors.tolist()


async def _score(metric, **inputs) -> float | None:
    if not all(inputs.values()):
        return None
    result = await metric.ascore(**inputs)
    return float(result.value) if isfinite(result.value) else None


class RagasEvaluationRunner:
    def __init__(self, llm: LLMService, embedding_model):
        self.judge = RagasJudge(llm)
        self.embeddings = RagasEmbeddings(embedding_model)

    async def evaluate(
        self,
        *,
        question: str,
        ground_truth: str,
        pipeline_result: PipelineResult,
    ) -> RagasMetrics:
        # Precision and noise sensitivity need individual chunks in retrieval order.
        contexts = [
            HybridPromptBuilder.render_context(RetrievedContext(chunks=[chunk]))
            for chunk in pipeline_result.context.chunks
        ]
        answer = pipeline_result.answer
        evidence = {"user_input": question, "retrieved_contexts": contexts}
        answer_input = {"user_input": question, "response": answer}
        judge = self.judge

        return RagasMetrics(
            context_precision=await _score(
                ContextPrecision(judge), **evidence, reference=ground_truth
            ),
            context_recall=await _score(
                ContextRecall(judge), **evidence, reference=ground_truth
            ),
            context_relevance=await _score(ContextRelevance(judge), **evidence),
            faithfulness=await _score(Faithfulness(judge), **evidence, response=answer),
            response_groundedness=await _score(
                ResponseGroundedness(judge),
                response=answer,
                retrieved_contexts=contexts,
            ),
            answer_relevancy=await _score(
                AnswerRelevancy(judge, self.embeddings), **answer_input
            ),
            answer_accuracy=await _score(
                AnswerAccuracy(judge), **answer_input, reference=ground_truth
            ),
            answer_correctness=await _score(
                AnswerCorrectness(judge, self.embeddings),
                **answer_input,
                reference=ground_truth,
            ),
            factual_correctness=await _score(
                FactualCorrectness(judge), response=answer, reference=ground_truth
            ),
            noise_sensitivity=await _score(
                NoiseSensitivity(judge),
                **evidence,
                response=answer,
                reference=ground_truth,
            ),
        )
