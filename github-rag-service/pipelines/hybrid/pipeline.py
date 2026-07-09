from core.llm import LLMService

from components.prompts.hybrid import (
    HybridPromptBuilder,
)

from components.retrieval.schemas import (
    RetrievalRequest,
)

from components.retrieval.service import (
    RetrievalService,  
)
from sqlalchemy.ext.asyncio import AsyncSession

class HybridPipeline:

    def __init__(
        self,
        db: AsyncSession,
        llm: LLMService,
    ):

        self.retrieval_service = RetrievalService(db)
        self.prompt_builder = HybridPromptBuilder()
        self.llm = llm

    async def run(
        self,
        *,
        question: str,
        repository_ids: list[int],
        top_k: int = 10,
    ) -> str:

        context = await (
            self.retrieval_service.retrieve(

                RetrievalRequest(

                    query=question,

                    repository_ids=repository_ids,

                    top_k=top_k,

                )

            )
        )

        prompt = self.prompt_builder.build(
            question=question,
            context=context,
        )

        return await self.llm.generate(
            prompt=prompt,
        )