from jose import jwt
from jose import JWTError

from schemas.auth import UserContext


def verify_token(
    token: str,
    jwt_public_key: str,
    algorithm: str,
) -> UserContext:

    try:

        payload = jwt.decode(
            token,
            jwt_public_key,
            algorithms=[algorithm],
        )

        return UserContext(
            user_id=payload["sub"],
            username=payload["username"],
            email=payload["email"],
            role=payload["role"],
        )

    except JWTError as exc:
        raise ValueError("Invalid token") from exc