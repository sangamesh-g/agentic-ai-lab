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

from domain.repositories.repository import (
    RepositoryRepository,
)

from domain.repositories.service import (
    RepositoryService,
)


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
        get_current_user
    ),
):

    repository_repo = RepositoryRepository(db)

    repository_service = RepositoryService(
        repository_repo
    )

    repository = (
        await repository_service
        .create_repository(
            user_id=current_user.user_id,
            repo_url=str(payload.repo_url),
        )
    )

    return repository

@router.get(
    "",
    response_model=list[RepositoryResponse],
)
async def list_repositories(
    db: AsyncSession = Depends(get_db),
    current_user: UserContext = Depends(
        get_current_user
    ),
):

    repository_repo = RepositoryRepository(db)

    repository_service = RepositoryService(
        repository_repo
    )

    return (
        await repository_service
        .list_repositories(
            current_user.user_id
        )
    )

@router.get(
    "/{repository_id}",
    response_model=RepositoryResponse,
)
async def get_repository(
    repository_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserContext = Depends(
        get_current_user
    ),
):

    repository_repo = RepositoryRepository(db)

    repository_service = RepositoryService(
        repository_repo
    )

    return (
        await repository_service
        .get_repository(
            repository_id=repository_id,
            user_id=current_user.user_id,
        )
    )

@router.post(
    "/{repository_id}/retry",
    response_model=RepositoryResponse,
)
async def retry_repository(
    repository_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserContext = Depends(
        get_current_user
    ),
):

    repository_repo = RepositoryRepository(db)

    repository_service = RepositoryService(
        repository_repo
    )

    return await repository_service.retry_repository(
        repository_id=repository_id,
        user_id=current_user.user_id,
    )

from fastapi import HTTPException

@router.delete(
    "/{repository_id}",
)
async def delete_repository(
    repository_id: int,
    current_user=Depends(
        get_current_user
    ),
    db=Depends(get_db),
):
    repository_repository = (
        RepositoryRepository(db)
    )

    repository_service = (
        RepositoryService(
            repository_repository
        )
    )

    try:

        return await (
            repository_service
            .delete_repository(
                repository_id=
                    repository_id,

                user_id=
                    current_user.user_id,
            )
        )

    except ValueError:

        raise HTTPException(
            status_code=404,
            detail="Repository not found",
        )

    except PermissionError:

        raise HTTPException(
            status_code=403,
            detail="Not authorized",
        )
    

from domain.synchronization.service import SynchronizationService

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

    repository_repository = (
        RepositoryRepository(db)
    )

    repository_service = (
        RepositoryService(
            repository_repository,
        )
    )

    return await (
        repository_service
        .synchronize_repository(
            repository_id=repository_id,
            user_id=current_user.user_id,
        )
    )