from fastapi import APIRouter
from fastapi import Depends

from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_current_user
from db.session import get_db

from schemas.auth import UserContext

from pipelines.rag.hybrid import HybridPipeline
from pipelines.rag.schemas import (
    HybridRAGRequest,
    HybridRAGResponse,
)

from core.state import state


router = APIRouter(
    prefix="/rag",
    tags=["RAG"],
)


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

    #
    # Future:
    # Validate repository ownership here if desired.
    #

    pipeline = HybridPipeline(

        db=db,

        model=state.cross_encoder,

        llm_service=state.llm,

    )

    answer = await pipeline.run(

        question=request.question,

        repository_ids=request.repository_ids,

        top_k=request.top_k,

    )

    return HybridRAGResponse(
        answer=answer,
    )