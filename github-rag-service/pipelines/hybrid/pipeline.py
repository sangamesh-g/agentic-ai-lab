from core.llm import LLMService
from components.prompts.hybrid import HybridPromptBuilder
from components.retrieval.schemas import RetrievalRequest
from components.retrieval.service import RetrievalService
from sqlalchemy.ext.asyncio import AsyncSession
from core.models.cross_encoder import CrossEncoder

class HybridPipeline:

    def __init__(
        self,
        db: AsyncSession,
        model: CrossEncoder,
        llm_service: LLMService,
    ):

        self.retrieval_service = RetrievalService(db,model=model)
        self.prompt_builder = HybridPromptBuilder()
        self.llm_service = llm_service

    async def run(
        self,
        *,
        question: str,
        repository_ids: list[int],
        top_k: int = 10,
    ) -> str:

        context = await self.retrieval_service.retrieve(

            RetrievalRequest(

                query=question,

                repository_ids=repository_ids,

                top_k=top_k,

            )

        )

        messages = self.prompt_builder.build(

            question=question,

            context=context,

        )

        response = await self.llm_service.generate(

            messages=messages,

        )

        return response