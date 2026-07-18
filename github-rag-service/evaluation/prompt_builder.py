import json

from pipelines.rag.schemas import PipelineResult


class EvaluationPromptBuilder:

    def build(
        self,
        *,
        question: str,
        ground_truth: str,
        pipeline_result: PipelineResult,
    ) -> list[dict[str, str]]:

        context = []

        for chunk in pipeline_result.context.chunks:

            context.append(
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
            )

        system_prompt = """
You are an expert evaluator for Retrieval-Augmented Generation systems.

Evaluate the generated answer.

Return ONLY valid JSON.

{
    "answer_relevancy": float,
    "faithfulness": float,
    "context_precision": float,
    "context_recall": float,
    "answer_correctness": float,
    "noise_sensitivity": float
}
"""

        user_prompt = f"""
Question

{question}

Ground Truth

{ground_truth}

Generated Answer

{pipeline_result.answer}

Retrieved Context

{chr(10).join(context)}
"""

        return [
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": user_prompt,
            },
        ]