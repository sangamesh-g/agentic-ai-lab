import time

from sqlalchemy.ext.asyncio import AsyncSession

from components.agents.retrieval.agent import RetrievalAgent
from components.retrieval.service import RetrievalService
from components.tools.retrieval import TargetedRetrievalTool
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
        cache,
    ):
        retrieval_service = RetrievalService(
            db=db,
            embedding_model=embedding_model,
            cross_encoder_model=cross_encoder_model,
            qdrant=qdrant,
            cache=cache,
        )

        targeted_tool = TargetedRetrievalTool(
            db=db,
        )

        self._agent = RetrievalAgent(
            retrieval_service=retrieval_service,
            targeted_tool=targeted_tool,
            llm=llm,
        )

    async def run(
        self,
        *,
        question: str,
        repository_id: int,
        top_k: int = 10,
        max_iterations: int = 2,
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
            retrieval_time=0.0,
            llm_time=0.0,
        )