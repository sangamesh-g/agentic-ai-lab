import asyncio
import json
import logging
import time
from pathlib import Path

from qdrant_client import QdrantClient
from sentence_transformers import CrossEncoder, SentenceTransformer
from sqlalchemy.ext.asyncio import AsyncSession

from components.prompts.hybrid import HybridPromptBuilder
from components.retrieval.schemas import RetrievalRequest, RetrievalResponse
from components.retrieval.service import RetrievalService
from core.llm import LLMService
from pipelines.hybrid.schemas import PipelineResult

logger = logging.getLogger(__name__)


def _append_jsonl(path: Path, record: dict) -> None:
    with path.open("a", encoding="utf-8") as file:
        json.dump(record, file, indent=2, ensure_ascii=False, default=str)
        file.write("\n")


class HybridPipeline:
    def __init__(
        self,
        db: AsyncSession,
        encoder_model: CrossEncoder,
        llm_service: LLMService,
        client: QdrantClient,
        embedding_model: SentenceTransformer,
    ):

        self.retrieval_service = RetrievalService(
            db, model=encoder_model, client=client, embedding_model=embedding_model
        )
        self.prompt_builder = HybridPromptBuilder()
        self.llm_service = llm_service

    async def run(
        self,
        *,
        question: str,
        repository_id: int,
        top_k: int = 10,
    ) -> PipelineResult:
        result, _ = await self.run_with_retrieval(
            question=question, repository_id=repository_id, top_k=top_k
        )
        return result

    async def run_with_retrieval(
        self,
        *,
        question: str,
        repository_id: int,
        top_k: int = 10,
    ) -> tuple[PipelineResult, RetrievalResponse]:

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

        log_entry = {
            "question": question,
            "repository_id": repository_id,
            "retrieval": {
                "top_k": top_k,
                "time_seconds": retrival_time,
                "chunks": context,  # if context contains retrieved chunks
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

        await asyncio.to_thread(_append_jsonl, output_file, log_entry)

        result = PipelineResult(
            answer=response,
            context=context.context,
            retrieval_results=context.results,
            retrieval_time=retrival_time,
            response_time=response_time,
            llm_time=response_time - retrival_time,
        )
        return result, context
