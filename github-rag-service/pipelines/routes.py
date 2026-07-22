from fastapi import APIRouter
from fastapi import Depends

from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_current_user
from db.session import get_db

from schemas.auth import UserContext
from utils.measure import measure_time

from pipelines.hybrid.pipeline import HybridPipeline
from pipelines.agentic.pipeline import AgenticPipeline

from pipelines.schemas import (
    HybridRAGRequest,
    HybridRAGResponse,
    AgenticRagRequest,
    AgenticRAGResponse,
)
from domain.repositories.service import RepositoryService
from core.state import state


router = APIRouter(
    prefix="/rag",
    tags=["RAG"],
)

@measure_time("Hybrid RAG Pipeline")
@router.post(
    "/hybrid",
    response_model=HybridRAGResponse,
)
async def hybrid_rag(

    request: HybridRAGRequest,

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

    #
    # Future:
    # Validate repository ownership here if desired.
    #

    pipeline = HybridPipeline(

        db=db,

        model=state.cross_encoder_model,

        llm_service=state.llm,

        client=state.qdrant,

        embedding_model=state.embedding_model,

    )

    answer = await pipeline.run(

        question=request.question,

        repository_id=request.repository_id,

        top_k=request.top_k,

    )

    return HybridRAGResponse(
        answer=answer.answer,
        response_time=answer.response_time,
    )


@router.post("/agentic")
async def agentic_rag(
    request: AgenticRagRequest,
    db=Depends(get_db),
    current_user: UserContext = Depends(get_current_user),
):
    await RepositoryService(
            db,
            state.qdrant,
            state.embedding_model
        ).validate_repository_access(
            repository_id=request.repository_id,
            user_id=current_user.user_id,
        )

    pipeline = AgenticPipeline(
        db=db,
        llm=state.llm,
        embedding_model=state.embedding_model,
        cross_encoder_model=state.cross_encoder_model,
        qdrant=state.qdrant,
        cache=state.cache,
    )

    response = await pipeline.run(
        question=request.question,
        repository_id=request.repository_id,
        top_k=request.top_k,
        max_iterations=request.max_iterations,
    )

    return AgenticRAGResponse(
        answer=response.answer,
        response_time=response.response_time,
        iteration=response.iteration,
    )