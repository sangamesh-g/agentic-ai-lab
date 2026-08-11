import time

from sqlalchemy.ext.asyncio import AsyncSession

from components.agents.retrieval.agent import RetrievalAgent
from components.retrieval.service import RetrievalService
from core.llm import LLMService
from pipelines.agentic.schemas import PipelineResult


class AgenticPipeline:

    def __init__(
        self,
        *,
        db: AsyncSession,
        llm: LLMService,
        embedding_model,
        cross_encoder_model,
        qdrant,
    ):
        retrieval_service = RetrievalService(
            db=db,
            embedding_model=embedding_model,
            model=cross_encoder_model,
            client=qdrant,
        )

        self._agent = RetrievalAgent(
            db=db,
            retrieval_service=retrieval_service,
            llm=llm,
        )

    async def run(
        self,
        *,
        question: str,
        repository_id: int,
        top_k: int = 10,
        max_iterations: int = 3,
    ) -> PipelineResult:

        start = time.perf_counter()

        result = await self._agent.run(
            question=question,
            repository_id=repository_id,
            top_k=top_k,
            max_iterations=max_iterations,
        )

        total = time.perf_counter() - start

        return PipelineResult(
            answer=result.answer,
            context=result.context,
            iteration=result.iteration,
            response_time=total,
        )