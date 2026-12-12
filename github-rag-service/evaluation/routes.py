# ruff: noqa: B008

import logging
import time

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_current_user
from core.state import state
from db.session import get_db
from domain.chunks.repository import ChunkRepository
from domain.repositories.service import RepositoryService
from evaluation.runner import EvaluationRunner
from evaluation.schemas import (
    EvaluationRequest,
    EvaluationResponse,
)
from pipelines.hybrid.pipeline import HybridPipeline
from schemas.auth import UserContext

logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/evaluation",
    tags=["Evaluation"],
)


@router.post(
    "",
    response_model=EvaluationResponse,
)
async def evaluate(
    request: EvaluationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: UserContext = Depends(
        get_current_user,
    ),
):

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

    start_time = time.perf_counter()

    metrics = await EvaluationRunner(state.llm, ChunkRepository(db)).evaluate(
        evaluation_id=request.evaluation_id,
        retrieval=retrieval,
        top_k=request.top_k,
        relevant_chunk_ids=request.relevant_chunk_ids,
        question=request.question,
        ground_truth=request.ground_truth,
        pipeline_result=pipeline_result,
    )

    logger.info(
        f"Evaluation completed in {time.perf_counter() - start_time:.2f} seconds"
    )

    return EvaluationResponse(
        evaluation_id=request.evaluation_id,
        pipeline_result=pipeline_result,
        metrics=metrics,
    )
