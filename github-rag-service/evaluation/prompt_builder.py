from pipelines.hybrid.schemas import PipelineResult
from langchain_core.messages import BaseMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from utils.measure import measure_time
class EvaluationPromptBuilder:

    
    system_prompt = """
You are an impartial evaluator for Retrieval-Augmented Generation (RAG) systems.

Your task is to independently evaluate a generated answer using the provided question, ground truth, generated answer, and retrieved context.

Evaluate each metric independently. Do NOT allow one metric to influence another.

Scoring:
- Every score must be a floating-point number between 0.0 and 1.0.
- 1.0 means perfect.
- 0.0 means complete failure.
- Intermediate scores should reflect partial satisfaction.

Metric definitions:

1. answer_relevancy
Measures how well the generated answer addresses the user's question.
Ignore factual correctness unless it affects relevance.

2. faithfulness
Measures whether every factual claim in the generated answer is fully supported by the retrieved context.
Do NOT use the ground truth when judging faithfulness.
Unsupported, hallucinated, or contradictory claims reduce this score.

3. context_precision
Measures how much of the retrieved context is actually useful for producing the answer.
Large amounts of irrelevant retrieved information reduce this score.

4. context_recall
Measures whether the retrieved context contains the information required to produce the ground-truth answer.
Missing important evidence reduces this score.

5. retrieved_context_completeness
Measures whether the retrieved context contains sufficient information to fully answer the user's question.
Consider the question, retrieved context, and ground truth.
A high score means the retrieved context contains nearly all information needed to produce the ground-truth answer, even if the generated answer failed to use it.
Missing important evidence should reduce this score.
Ignore the quality of the generated answer when evaluating this metric.

6. answer_correctness
Measures factual correctness by comparing the generated answer with the ground truth.
Minor wording differences should not reduce the score.
Incorrect or missing facts should.

7. noise_sensitivity
Measures whether irrelevant or misleading retrieved context appears to have influenced the generated answer.
If the answer relies only on relevant evidence, assign a high score.
If irrelevant context changes or degrades the answer, assign a low score.

Important rules:

- Evaluate every metric independently using only its definition.
- A high or low score for one metric must not affect any other metric.
- Do not average or infer one metric from another.
- Do not explain your reasoning.
- Do not include markdown.
- Do not include additional fields.
- Return ONLY valid JSON.

Return exactly:

{
  "answer_relevancy": float,
  "faithfulness": float,
  "context_precision": float,
  "context_recall": float,
  "retrieved_context_completeness": float,
  "answer_correctness": float,
  "noise_sensitivity": float
}
"""

    user_prompt = """
Question

{question}

Ground Truth

{ground_truth}

Generated Answer

{generated_answer}

Retrieved Context

{context}
"""

    prompt = ChatPromptTemplate.from_messages(
                [
                    (SystemMessage(content=system_prompt)),
                    ("human", user_prompt),
                ]
            )

    @measure_time("prompt_builder.build")
    def build(
        self,
        *,
        question: str,
        ground_truth: str,
        pipeline_result: PipelineResult,
    ) -> list[BaseMessage]:

        context = []

        context = "\n".join(
            "\n".join(
                [
                    "=" * 60,
                    f"File: {chunk.file_path}",
                    f"Symbol: {chunk.qualified_name}",
                    f"Type: {chunk.chunk_type}",
                    f"Lines: {chunk.start_line}-{chunk.end_line}",
                    "",
                    chunk.content,
                ]
            )
            for chunk in pipeline_result.context.chunks
        )
        
        return self.prompt.format_messages(
            question=question,
            ground_truth=ground_truth,
            generated_answer=pipeline_result.answer,
            context=context
        )