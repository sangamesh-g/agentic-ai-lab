from contextlib import asynccontextmanager

from fastapi import FastAPI

from core.config import settings
from core.state import state


@asynccontextmanager
async def lifespan(app: FastAPI):

    try:

        if not settings.jwt_public_key:
            raise RuntimeError(
                "JWT_PUBLIC_KEY is not configured"
            )

        state.public_key = settings.jwt_public_key

        print("Public key loaded")

    except Exception as exc:

        print(f"Failed loading public key: {exc}")
        raise

    yield

    print("Application shutdown")