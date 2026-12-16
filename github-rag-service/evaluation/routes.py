# ruff: noqa: B008

import asyncio
import json
import logging
import time
from pathlib import Path

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_current_user
from components.prompts.hybrid import HybridPromptBuilder
from components.retrieval.schemas import RetrievalResponse
from core.state import state
from db.session import get_db
from domain.chunks.repository import ChunkRepository
from domain.repositories.service import RepositoryService
from evaluation.benchmark import (
    BenchmarkRequest,
    BenchmarkResponse,
    BenchmarkResult,
    compare_scores,
)
from evaluation.runner import EvaluationRunner
from evaluation.schemas import (
    EvaluationRequest,
    EvaluationResponse,
    RagasEvaluationResponse,
)
from pipelines.hybrid.pipeline import HybridPipeline
from pipelines.hybrid.schemas import PipelineResult
from schemas.auth import UserContext

logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/evaluation",
    tags=["Evaluation"],
)


MANUAL_LOG = Path("logs/metrics.jsonl")
RAGAS_LOG = Path("logs/ragas_metrics.jsonl")
BENCHMARK_LOG = Path("logs/benchmark.jsonl")


def _append_metric(record: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n")


async def _run_evaluation_pipeline(
    request: EvaluationRequest,
    db: AsyncSession,
    current_user: UserContext,
    log_path: Path,
) -> tuple[PipelineResult, RetrievalResponse]:
    await RepositoryService(
        db, state.qdrant, state.embedding_model
    ).validate_repository_access(
        repository_id=request.repository_id,
        user_id=current_user.user_id,
    )

    hybrid_pipeline = HybridPipeline(
        db=db,
        llm_service=state.llm,
        embedding_model=state.embedding_model,
        encoder_model=state.cross_encoder_model,
        client=state.qdrant,
    )
    pipeline_result, retrieval = await hybrid_pipeline.run_with_retrieval(
        repository_id=request.repository_id,
        question=request.question,
        top_k=request.top_k,
    )
    messages = HybridPromptBuilder().build(
        question=request.question, context=retrieval.context
    )
    await asyncio.to_thread(
        _append_metric,
        {
            **request.model_dump(mode="json"),
            "event": "context_built",
            "context": HybridPromptBuilder.render_context(retrieval.context),
            "context_chunk_ids": [chunk.chunk_id for chunk in retrieval.context.chunks],
            "messages": [message.model_dump(mode="json") for message in messages],
            "retrieved_chunk_ids": retrieval.retrieved_chunk_ids,
            "reranked_chunk_ids": retrieval.reranked_chunk_ids,
        },
        log_path,
    )
    return pipeline_result, retrieval


@router.post("/benchmark", response_model=BenchmarkResponse)
async def benchmark(
    request: BenchmarkRequest,
    db: AsyncSession = Depends(get_db),
    current_user: UserContext = Depends(get_current_user),
) -> BenchmarkResponse:
    from evaluation.ragas_evaluator import RagasEvaluationRunner

    manual_runner = EvaluationRunner(state.llm, ChunkRepository(db))
    ragas_runner = RagasEvaluationRunner(state.llm, state.embedding_model)
    results = []
    for case in request.cases:
        evaluation = EvaluationRequest(
            repository_id=request.repository_id,
            top_k=request.top_k,
            **case.model_dump(),
        )
        pipeline_result, retrieval = await _run_evaluation_pipeline(
            evaluation,
            db,
            current_user,
            BENCHMARK_LOG,
        )
        manual_scores = await manual_runner.evaluate(
            evaluation_id=evaluation.evaluation_id,
            question=case.question,
            ground_truth=case.ground_truth,
            pipeline_result=pipeline_result,
            retrieval=retrieval,
            top_k=request.top_k,
            relevant_chunk_ids=case.relevant_chunk_ids,
        )
        ragas_scores = await ragas_runner.evaluate(
            question=case.question,
            ground_truth=case.ground_truth,
            pipeline_result=pipeline_result,
        )
        results.append(
            BenchmarkResult(
                evaluation_id=evaluation.evaluation_id,
                question=case.question,
                ground_truth=case.ground_truth,
                answer=pipeline_result.answer,
                manual=manual_scores,
                ragas=ragas_scores,
            )
        )

    report = BenchmarkResponse(
        model=state.llm.model, cases=results, comparisons=compare_scores(results)
    )
    await asyncio.to_thread(
        _append_metric, report.model_dump(mode="json"), BENCHMARK_LOG
    )
    return report


async def _log_completed(
    response: EvaluationResponse | RagasEvaluationResponse, log_path: Path
) -> None:
    await asyncio.to_thread(
        _append_metric,
        {
            "evaluation_id": str(response.evaluation_id),
            "event": "evaluation_completed",
            "answer": response.pipeline_result.answer,
            "metrics": response.metrics.model_dump(mode="json"),
            "retrieval_time": response.pipeline_result.retrieval_time,
            "llm_time": response.pipeline_result.llm_time,
            "response_time": response.pipeline_result.response_time,
            **(
                {"model": response.model}
                if isinstance(response, RagasEvaluationResponse)
                else {}
            ),
        },
        log_path,
    )


@router.post("/ragas", response_model=RagasEvaluationResponse)
async def evaluate_ragas(
    request: EvaluationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: UserContext = Depends(get_current_user),
) -> RagasEvaluationResponse:
    from evaluation.ragas_evaluator import RagasEvaluationRunner

    pipeline_result, _ = await _run_evaluation_pipeline(
        request, db, current_user, RAGAS_LOG
    )
    runner = RagasEvaluationRunner(state.llm, state.embedding_model)
    metrics = await runner.evaluate(
        question=request.question,
        ground_truth=request.ground_truth,
        pipeline_result=pipeline_result,
    )
    response = RagasEvaluationResponse(
        evaluation_id=request.evaluation_id,
        model=state.llm.model,
        pipeline_result=pipeline_result,
        metrics=metrics,
    )

    await _log_completed(response, RAGAS_LOG)
    return response


@router.post("", response_model=EvaluationResponse)
async def evaluate(
    request: EvaluationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: UserContext = Depends(get_current_user),
):
    pipeline_result, retrieval = await _run_evaluation_pipeline(
        request, db, current_user, MANUAL_LOG
    )

    # pipeline_result=PipelineResult(
    #     answer= "MongoDB is configured in the project using environment variables and `pymongo.MongoClient`.\n\nHere's how it's set up:\n\n1.  **Settings Retrieval**: In `studenttribe/settings.py`, the MongoDB connection URI and database name are loaded from environment variables:\n    *   `MONGO_URI = os.getenv(\"MONGO_URI\")`\n    *   `MONGO_DB = os.getenv(\"MONGO_DB\")`\n\n2.  **Client Initialization**:\n    *   Both `account/mongo_client.py` and `manager/mongo_client.py` import `MongoClient` from `pymongo` and `settings` from `django.conf`.\n    *   They then initialize a MongoDB client and select the database using the retrieved settings:\n        ```python\n        # account/mongo_client.py and manager/mongo_client.py\n        from pymongo import MongoClient\n        from django.conf import settings\n        client = MongoClient(settings.MONGO_URI)\n        db = client[settings.MONGO_DB]\n        ```\n    *   The `db` object, representing the connected MongoDB database, is then used throughout the application for database operations.\n\n3.  **Usage Examples**:\n    *   In `account/models.py`, the `create_user_profile` function uses `db.users.find_one` to check for existing users and `db.users.insert_one` to create new ones.\n    *   In `account/views.py`, the `send_otp` function uses `db.users.find_one` to search for users by phone number.\n    *   In `manager/analytics_views.py`, the `delete_invoice` function uses `db.invoices.delete_one` to remove an invoice.",
    #     context=RetrievedContext(
    #         chunks=[
    #             ContextChunk(
    #                 repository_id=1,
    #                 document_id=389,
    #                 chunk_id=1190,
    #                 file_path='account/email_utils.py',
    #                 qualified_name='__module__',
    #                 chunk_type='MODULE',
    #                 start_line=1,
    #                 end_line=56,
    #                 content='import requests\nfrom django.conf import settings\nfrom django.core.exceptions import ImproperlyConfigured\nfrom django.http import JsonResponse\nfrom django.shortcuts import redirect, render\nfrom account.models import *\nfrom account.views import *\nimport requests\nfrom django.template.loader import render_to_string'
    #             ),
    #             ContextChunk(
    #                 repository_id=1,
    #                 document_id=391,
    #                 chunk_id=1207,
    #                 file_path='account/models.py',
    #                 qualified_name='create_user_profile',
    #                 chunk_type='FUNCTION',
    #                 start_line=143,
    #                 end_line=230,
    #                 content='@receiver(post_save, sender=User)\ndef create_user_profile(sender, instance, created, **kwargs):\n    if created:\n        # Create Django Profile first\n        profile = Profile.objects.create(user=instance)\n        ...'
    #             ),
    #             ContextChunk(
    #                 repository_id=1,
    #                 document_id=392,
    #                 chunk_id=1242,
    #                 file_path='account/mongo_client.py',
    #                 qualified_name='__module__',
    #                 chunk_type='MODULE',
    #                 start_line=2,
    #                 end_line=6,
    #                 content='from pymongo import MongoClient\nfrom django.conf import settings\nclient = MongoClient(settings.MONGO_URI)\ndb = client[settings.MONGO_DB]'
    #             ),
    #             ContextChunk(
    #                 repository_id=1,
    #                 document_id=399,
    #                 chunk_id=1290,
    #                 file_path='account/views.py',
    #                 qualified_name='send_otp',
    #                 chunk_type='FUNCTION',
    #                 start_line=475,
    #                 end_line=596,
    #                 content='@csrf_exempt\n@require_http_methods(["POST"])\ndef send_otp(request):\n    """Send OTP to phone number with proper tracking and cooldown"""\n    try:\n        data = json.loads(request.body)\n        phone_number = data.get("phone_number", "").strip()\n        ...'
    #             ),
    #             ContextChunk(
    #                 repository_id=1,
    #                 document_id=414,
    #                 chunk_id=1597,
    #                 file_path='manager/analytics_views.py',
    #                 qualified_name='delete_invoice',
    #                 chunk_type='FUNCTION',
    #                 start_line=1074,
    #                 end_line=1085,
    #                 content='def delete_invoice(request, invoice_id):\n    """Delete an invoice by its MongoDB ID."""\n    try:\n        result = db.invoices.delete_one({"_id": ObjectId(invoice_id)})\n        ...'
    #             ),
    #             ContextChunk(
    #                 repository_id=1,
    #                 document_id=418,
    #                 chunk_id=1655,
    #                 file_path='manager/mongo_client.py',
    #                 qualified_name='__module__',
    #                 chunk_type='MODULE',
    #                 start_line=2,
    #                 end_line=6,
    #                 content='from pymongo import MongoClient\nfrom django.conf import settings\nclient = MongoClient(settings.MONGO_URI)\ndb = client[settings.MONGO_DB]'
    #             ),
    #             ContextChunk(
    #                 repository_id=1,
    #                 document_id=570,
    #                 chunk_id=1755,
    #                 file_path='studenttribe/asgi.py',
    #                 qualified_name='__module__',
    #                 chunk_type='MODULE',
    #                 start_line=1,
    #                 end_line=16,
    #                 content='"""\nASGI config for lms project.\n"""\nimport os\nfrom django.core.asgi import get_asgi_application\napplication = get_asgi_application()'
    #             ),
    #             ContextChunk(
    #                 repository_id=1,
    #                 document_id=572,
    #                 chunk_id=1759,
    #                 file_path='studenttribe/settings.py',
    #                 qualified_name='__module__',
    #                 chunk_type='MODULE',
    #                 start_line=1,
    #                 end_line=288,
    #                 content='"""\nDjango settings for lms project.\n"""\nimport os\nfrom pathlib import Path\nfrom dotenv import load_dotenv\nMONGO_URI = os.getenv("MONGO_URI")\nMONGO_DB = os.getenv("MONGO_DB")\n...'
    #             )
    #         ]
    #     )
    # )

    evaluation_runner = EvaluationRunner(
        llm=state.llm,
        chunks=ChunkRepository(db),
    )

    start_time = time.perf_counter()

    metrics = await evaluation_runner.evaluate(
        evaluation_id=request.evaluation_id,
        question=request.question,
        ground_truth=request.ground_truth,
        retrieval=retrieval,
        relevant_chunk_ids=request.relevant_chunk_ids,
        top_k=request.top_k,
        pipeline_result=pipeline_result,
    )

    logger.info(
        f"Evaluation completed in {time.perf_counter() - start_time:.2f} seconds"
    )

    response = EvaluationResponse(
        evaluation_id=request.evaluation_id,
        pipeline_result=pipeline_result,
        metrics=metrics,
    )
    await _log_completed(response, MANUAL_LOG)
    return response
