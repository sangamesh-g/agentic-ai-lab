from fastapi import Depends
from fastapi import HTTPException
from fastapi import status

from fastapi.security import HTTPBearer
from fastapi.security import HTTPAuthorizationCredentials

from core.config import settings
from core.security import verify_token
from core.state import state

from schemas.auth import UserContext


bearer_scheme = HTTPBearer()

# dependency injection
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(
        bearer_scheme
    ),
) -> UserContext:

    if not settings.jwt_public_key:

        raise HTTPException(
            status_code=500,
            detail="Public key unavailable"
        )

    try:

        return verify_token(
            token=credentials.credentials,
            jwt_public_key=settings.jwt_public_key,
            algorithm=settings.jwt_algorithm,
        )

    except Exception:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )