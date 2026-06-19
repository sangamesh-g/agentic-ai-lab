from fastapi import APIRouter
from fastapi import Depends

from api.deps import get_current_user

from schemas.auth import UserContext


router = APIRouter(
    tags=["Auth"]
)


@router.get("/me")
async def me(
    current_user: UserContext = Depends(
        get_current_user
    )
):

    return current_user