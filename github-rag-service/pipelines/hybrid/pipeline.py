from core.llm import LLMService
from components.prompts.hybrid import HybridPromptBuilder
from components.retrieval.schemas import RetrievalRequest
from components.retrieval.service import RetrievalService
from pipelines.schemas import HybridPipelineResult
from sqlalchemy.ext.asyncio import AsyncSession
from sentence_transformers import CrossEncoder,SentenceTransformer
from qdrant_client import QdrantClient

import time

class HybridPipeline:

    def __init__(
        self,
        db: AsyncSession,
        model: CrossEncoder,
        llm_service: LLMService,
        client:QdrantClient,
        embedding_model: SentenceTransformer,
    ):

        self.retrieval_service = RetrievalService(db,model=model,client=client,embedding_model=embedding_model)
        self.prompt_builder = HybridPromptBuilder()
        self.llm_service = llm_service

    async def run(
        self,
        *,
        question: str,
        repository_id: int,
        top_k: int = 10,
    ) -> str:
        
        start_time = time.perf_counter()

        context = await self.retrieval_service.retrieve(

            RetrievalRequest(

                query=question,

                repository_id=repository_id,

                top_k=top_k,

                stream=True,

            )

        )

        messages = self.prompt_builder.build(

            question=question,

            context=context,

        )

        print("Messages:\n")
        print(messages)

        response = await self.llm_service.generate(

            messages=messages,

        )

        response_time = time.perf_counter() - start_time

        return HybridPipelineResult(
            answer=response,
            context=context,
            response_time=response_time,
        )