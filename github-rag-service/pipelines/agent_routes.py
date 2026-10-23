from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_current_user
from db.session import get_db

from schemas.auth import UserContext

from core.state import state

from domain.repositories.service import RepositoryService

from pipelines.coding.pipelines import CodingPipeline
from pipelines.coding.schemas import (
    RunCodingRequest,
    RunCodingResponse,
    CodeInterruptResponse,
    InterruptType,
    AgentStatusResponse,
    PipelineStatus,
)

router = APIRouter(
    prefix="/agent",
    tags=["Coding Agent"],
)


def build_pipeline(
    db: AsyncSession,
    clone_path: str,
) -> CodingPipeline:

    #
    # Later:
    # return state.coding_pipeline
    #

    from components.retrieval.service import RetrievalService

    from components.agents.planner.agent import PlannerAgent

    from components.agents.coding.agent import CodingAgent

    from components.agents.executor.service import ExecutorService

    from components.github.service import GitExecutionService

    from pipelines.coding.nodes import CodingNodes

    retrieval = RetrievalService(
        db=db,
        client=state.qdrant,
        embedding_model=state.embedding_model,
        model=state.cross_encoder_model,
    )

    planner = PlannerAgent(
        db=db,
        parser=state.code_parser,
        llm=state.llm,
        clone_path=clone_path,
    )

    coding = CodingAgent(
        db=db,
        parser=state.code_parser,
        llm=state.llm,
        clone_path=clone_path
    )

    executor = ExecutorService(
        db=db,
        parser=state.code_parser,
        clone_path=clone_path,
    )

    git = GitExecutionService()

    nodes = CodingNodes(
        retrieval,
        planner,
        coding,
        executor,
        git,
    )

    return CodingPipeline(
        nodes,
        state.checkpointer,
        db
    )


async def get_pipeline_by_thread_id(
    thread_id: str,
    db: AsyncSession = Depends(get_db),
) -> CodingPipeline:
    repository = CodingPipelineRepository(db)

    pipeline_record = await repository.get_by_thread_id(thread_id)

    if pipeline_record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Coding pipeline not found.",
        )

    return build_pipeline(db, clone_path=pipeline_record.clone_path)


@router.post(
    "/run",
    response_model=RunCodingResponse,
)
async def run_agent(

    request: RunCodingRequest,

    db: AsyncSession = Depends(get_db),

    current_user: UserContext = Depends(
        get_current_user,
    ),

):

    repo = await RepositoryService(
        db=db,
        qdrant=state.qdrant,
        embedding_model=state.embedding_model,
    ).validate_repository_access(
        repository_id=request.repository_id,
        user_id=current_user.user_id,
    )

    pipeline = build_pipeline(db, clone_path=repo.clone_path)

    return await pipeline.run(

        goal=request.goal,

        repository_id=request.repository_id,

        repo_url=repo.clone_path,

    )


@router.post(
    "/{thread_id}/resume",
    response_model=RunCodingResponse,
)
async def resume_pipeline(

    thread_id: str,

    response: CodeInterruptResponse,

    db: AsyncSession = Depends(get_db),

    current_user: UserContext = Depends(
        get_current_user,
    ),

):

    pipeline = get_pipeline_by_thread_id(db)

    status = await pipeline.status(
        thread_id,
    )

    if status.status != PipelineStatus.WAITING_FOR_INTERRUPT:

        raise HTTPException(
            status_code=409,
            detail="Pipeline is not waiting for an interrupt.",
        )

    return await pipeline.resume(

        thread_id=thread_id,

        response=response,

    )


@router.get(
    "/{thread_id}",
    response_model=AgentStatusResponse,
)
async def get_status(

    thread_id: str,

    db: AsyncSession = Depends(get_db),

    current_user: UserContext = Depends(
        get_current_user,
    ),

):

    pipeline = get_pipeline_by_thread_id(db)

    return await pipeline.status(
        thread_id,
    )


@router.post(
    "/{thread_id}/cancel",
    response_model=AgentStatusResponse,
)
async def cancel(

    thread_id: str,

    db: AsyncSession = Depends(get_db),

    current_user: UserContext = Depends(
        get_current_user,
    ),

):

    pipeline = get_pipeline_by_thread_id(db)

    status = await pipeline.status(
        thread_id,
    )

    if status.status in (
        PipelineStatus.COMPLETED,
        PipelineStatus.CANCELLED,
    ):

        raise HTTPException(
            status_code=409,
            detail=f"Pipeline already {status.status.value}.",
        )

    return await pipeline.cancel(
        thread_id,
    )


@router.post(
    "/{thread_id}/retry",
    response_model=RunCodingResponse,
)
async def retry_pipeline(
    thread_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: UserContext = Depends(
        get_current_user,
    ),
):

    pipeline = get_pipeline_by_thread_id(db)

    status = await pipeline.status(thread_id)

    if (
        status.status != PipelineStatus.WAITING_FOR_INTERRUPT
        or status.interrupt is None
        or status.interrupt.type != InterruptType.RETRY
    ):
        raise HTTPException(
            status_code=409,
            detail="Pipeline is not waiting for retry.",
        )

    return await pipeline.resume(
        thread_id=thread_id,
        response=CodeInterruptResponse(
            approved=True,
        ),
    )

from pipelines.coding.schemas import CodingPipelineDetailsResponse
from pipelines.coding.repository import CodingPipelineRepository


@router.get(
    "/{thread_id}",
    response_model=CodingPipelineDetailsResponse,
)
async def get_coding_pipeline(
    thread_id: str,
    db: AsyncSession = Depends(get_db),
):
    repository = CodingPipelineRepository(db)

    pipeline = await repository.get_by_thread_id(
        thread_id,
    )

    if pipeline is None:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Coding pipeline not found.",
        )

    return CodingPipelineDetailsResponse(
        id=pipeline.id,
        thread_id=pipeline.thread_id,
        repository_id=pipeline.repository_id,
        clone_path=pipeline.clone_path,
        goal=pipeline.goal,
        status=pipeline.status,
        current_task_id=pipeline.current_task_id,
        answer=pipeline.answer,
        error_message=pipeline.error_message,
        created_at=pipeline.created_at,
        updated_at=pipeline.updated_at,
        started_at=pipeline.started_at,
        completed_at=pipeline.completed_at,
    )
