from core.llm import LLMService
from components.prompts.hybrid import HybridPromptBuilder
from components.retrieval.schemas import RetrievalRequest
from components.retrieval.service import RetrievalService
from pipelines.hybrid.schemas import PipelineResult
from sqlalchemy.ext.asyncio import AsyncSession
from sentence_transformers import CrossEncoder,SentenceTransformer
from qdrant_client import QdrantClient

import time
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

class HybridPipeline:

    def __init__(
        self,
        db: AsyncSession,
        encoder_model: CrossEncoder,
        llm_service: LLMService,
        client:QdrantClient,
        embedding_model: SentenceTransformer,
    ):

        self.retrieval_service = RetrievalService(db,model=encoder_model,client=client,embedding_model=embedding_model)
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

            )

        )

        retrival_time = time.perf_counter() - start_time

        messages = self.prompt_builder.build(

            question=question,

            context=context.context,

        )

        # print("Messages:\n")
        # print(messages)

        response = await self.llm_service.generate(

            messages=messages,

        )

        response_time = time.perf_counter() - start_time

        log_entry={
                    "question": question,
                    "repository_id": repository_id,
                    "retrieval": {
                        "top_k": top_k,
                        "time_seconds": retrival_time,
                        "chunks": context,   # if context contains retrieved chunks
                    },
                    "prompt": messages,
                    "llm": {
                        "answer": response,
                        "time_seconds": response_time - retrival_time,
                    },
                    "metrics": {
                        "total_time_response": response_time,
                    },
                }
        
        output_file = Path("logs/hybrid.jsonl")

        with output_file.open("a", encoding="utf-8") as f:
            json.dump(
                log_entry,
                f,
                indent=2,
                ensure_ascii=False,
                default=str,
            )
            f.write("\n")

        return PipelineResult(
            answer=response,
            context=context.context,
            retrieval_results=context.results,
            retrieval_time=retrival_time,
            response_time=response_time,
            llm_time=response_time - retrival_time,
        )