from fastapi import APIRouter, Depends

from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_current_user
from db.session import get_db
from core.state import state
from schemas.auth import UserContext
from domain.repositories.service import RepositoryService

from evaluation.runner import EvaluationRunner
from evaluation.schemas import (
    EvaluationRequest,
    EvaluationResponse,
)

from pipelines.hybrid.pipeline import HybridPipeline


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
        db,
        state.qdrant,
        state.embedding_model
    ).validate_repository_access(
        repository_id=request.repository_id,
        user_id=current_user.user_id,
    )

    hybrid_pipeline = HybridPipeline(
        db=db,
        llm_service=state.llm,
        embedding_model=state.embedding_model,
        cross_encoder_model=state.cross_encoder_model,
        client=state.qdrant,
    )

    pipeline_result = await hybrid_pipeline.run(
        repository_id=request.repository_id,
        question=request.question,
        top_k=request.top_k,
    )

    evaluation_runner = EvaluationRunner(
        llm=state.llm,
        embedding_model=state.embedding_model,
    )

    metrics = await evaluation_runner.evaluate(
        question=request.question,
        ground_truth=request.ground_truth,
        pipeline_result=pipeline_result,
    )

    return EvaluationResponse(
        pipeline_result=pipeline_result,
        metrics=metrics,
    )