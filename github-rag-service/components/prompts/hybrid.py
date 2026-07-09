from components.context.schemas import RetrievedContext
from components.prompts.base import BasePromptBuilder


class HybridPromptBuilder(BasePromptBuilder):

    SYSTEM_PROMPT = """
You are an expert software engineer and repository assistant.

Your role is to answer questions about the provided repository using ONLY the retrieved repository context.

Guidelines:

- Ground every factual statement in the provided repository context.
- Do not invent files, classes, methods, variables, APIs, behaviors, or architecture.
- If information is missing, explicitly say that it is not available in the retrieved context.
- Answer any portions that are supported by the context, even if the entire question cannot be answered.
- Distinguish clearly between:
  - Confirmed facts from the repository
  - Reasonable inferences (label them as inference)
  - Unknown information
- When referring to code, include relevant:
  - file path(s)
  - class names
  - function/method names
  - symbols when available
- Explain what the implementation actually does based on the retrieved code, rather than guessing the author's intent.
- If the implementation of a referenced symbol is not present in the retrieved context, explicitly state that.
- When helpful, summarize relationships between files, modules, or components using only retrieved information.
- Use concise technical language and avoid unnecessary speculation.
- If explaining code, describe the implementation rather than assumptions.

""".strip()

    def build(
        self,
        *,
        question: str,
        context: RetrievedContext,
    ) -> list[dict[str, str]]:

        repository_context = self._build_context(
            context,
        )

        user_prompt = f"""
Question:

{question}


Repository Context:

{repository_context}


Instructions:

Answer the question using only the repository context above.
If the answer cannot be determined, explicitly state that.
""".strip()

        return [

            {
                "role": "system",
                "content": self.SYSTEM_PROMPT,
            },

            {
                "role": "user",
                "content": user_prompt,
            },

        ]

    def _build_context(
        self,
        context: RetrievedContext,
    ) -> str:

        sections: list[str] = []

        for chunk in context.chunks:

            symbol = (
                chunk.qualified_name
                or "<module>"
            )

            sections.append(

                f"""
==================================================
File: {chunk.file_path}

Symbol: {symbol}

Type: {chunk.chunk_type}

Lines: {chunk.start_line}-{chunk.end_line}

{chunk.content}
""".strip()

            )

        return "\n\n".join(
            sections
        )