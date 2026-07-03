from fastapi import APIRouter
from fastapi import Depends

from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_current_user

from db.session import get_db

from schemas.auth import UserContext

from domain.repositories.schema import (
    RepositoryCreate,
    RepositoryResponse,
)

from domain.repositories.service import (
    RepositoryService,
)

from core.state import state

router = APIRouter(
    prefix="/repositories",
    tags=["Repositories"],
)


@router.post(
    "",
    response_model=RepositoryResponse,
)
async def create_repository(
    payload: RepositoryCreate,
    db: AsyncSession = Depends(get_db),
    current_user: UserContext = Depends(
        get_current_user,
    ),
):

    return await RepositoryService(
        db,
        state.qdrant,
        state.embedding_model,
    ).create_repository(
        user_id=current_user.user_id,
        repo_url=str(payload.repo_url),
    )


@router.get(
    "",
    response_model=list[RepositoryResponse],
)
async def list_repositories(
    db: AsyncSession = Depends(get_db),
    current_user: UserContext = Depends(
        get_current_user,
    ),
):

    return await RepositoryService(
        db,
        state.qdrant,
        state.embedding_model,
    ).list_repositories(
        current_user.user_id,
    )


@router.get(
    "/{repository_id}",
    response_model=RepositoryResponse,
)
async def get_repository(
    repository_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserContext = Depends(
        get_current_user,
    ),
):

    return await RepositoryService(
        db,
        state.qdrant,
        state.embedding_model,
    ).get_repository(
        repository_id=repository_id,
        user_id=current_user.user_id,
    )


@router.post(
    "/{repository_id}/retry",
    response_model=RepositoryResponse,
)
async def retry_repository(
    repository_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserContext = Depends(
        get_current_user,
    ),
):

    return await RepositoryService(
        db,
        state.qdrant,
        state.embedding_model,
    ).retry_repository(
        repository_id=repository_id,
        user_id=current_user.user_id,
    )


@router.post(
    "/{repository_id}/sync",
)
async def synchronize_repository(
    repository_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserContext = Depends(
        get_current_user,
    ),
):

    return await RepositoryService(
        db,
        state.qdrant,
        state.embedding_model,
    ).synchronize_repository(
        repository_id=repository_id,
        user_id=current_user.user_id,
    )


@router.delete(
    "/{repository_id}",
)
async def delete_repository(
    repository_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserContext = Depends(
        get_current_user,
    ),
):

    return await RepositoryService(
        db,
        state.qdrant,
        state.embedding_model,
    ).delete_repository(
        repository_id=repository_id,
        user_id=current_user.user_id,
    )