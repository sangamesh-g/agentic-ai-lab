import hashlib
import json
import logging
from contextlib import asynccontextmanager
from typing import Any, Type, TypeVar

from pydantic import BaseModel
from redis.asyncio import Redis
from redis.asyncio.lock import Lock

from core.config import settings

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class Cache:

    def __init__(self) -> None:
        self._redis: Redis | None = None

    #
    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    #

    async def initialize(self) -> None:

        self._redis = Redis(
            host=settings.redis_host,
            port=settings.redis_port,
            db=settings.redis_db,
            password=settings.redis_password,
            username=settings.redis_username,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5,
            health_check_interval=30,
        )

        await self.ping()

        logger.info("Redis cache initialized.")

    async def close(self) -> None:

        if self._redis is not None:
            await self._redis.close()

    #
    # ------------------------------------------------------------------
    # Health
    # ------------------------------------------------------------------
    #

    async def ping(self) -> bool:

        return await self.redis.ping()

    async def health(self) -> dict:

        return {
            "connected": await self.ping(),
        }

    #
    # ------------------------------------------------------------------
    # Basic operations
    # ------------------------------------------------------------------
    #

    async def get(
        self,
        key: str,
    ) -> str | None:

        return await self.redis.get(key)

    async def set(
        self,
        key: str,
        value: str,
        *,
        ttl: int | None = None,
    ) -> bool:

        return await self.redis.set(
            key,
            value,
            ex=ttl,
        )

    async def delete(
        self,
        *keys: str,
    ) -> int:

        if not keys:
            return 0

        return await self.redis.delete(*keys)

    async def exists(
        self,
        key: str,
    ) -> bool:

        return bool(
            await self.redis.exists(key)
        )

    async def expire(
        self,
        key: str,
        ttl: int,
    ) -> bool:

        return await self.redis.expire(
            key,
            ttl,
        )

    async def ttl(
        self,
        key: str,
    ) -> int:

        return await self.redis.ttl(key)

    #
    # ------------------------------------------------------------------
    # Numeric
    # ------------------------------------------------------------------
    #

    async def increment(
        self,
        key: str,
        amount: int = 1,
    ) -> int:

        return await self.redis.incrby(
            key,
            amount,
        )

    async def decrement(
        self,
        key: str,
        amount: int = 1,
    ) -> int:

        return await self.redis.decrby(
            key,
            amount,
        )

    #
    # ------------------------------------------------------------------
    # JSON
    # ------------------------------------------------------------------
    #

    async def get_json(
        self,
        key: str,
    ) -> dict | list | None:

        value = await self.get(key)

        if value is None:
            return None

        return json.loads(value)

    async def set_json(
        self,
        key: str,
        value: Any,
        *,
        ttl: int | None = None,
    ) -> bool:

        return await self.set(
            key,
            json.dumps(value),
            ttl=ttl,
        )

    #
    # ------------------------------------------------------------------
    # Pydantic
    # ------------------------------------------------------------------
    #

    async def get_model(
        self,
        key: str,
        model: Type[T],
    ) -> T | None:

        value = await self.get(key)

        if value is None:
            return None

        return model.model_validate_json(value)

    async def set_model(
        self,
        key: str,
        value: BaseModel,
        *,
        ttl: int | None = None,
    ) -> bool:

        return await self.set(
            key,
            value.model_dump_json(),
            ttl=ttl,
        )

    #
    # ------------------------------------------------------------------
    # Batch
    # ------------------------------------------------------------------
    # mget
    # mset
    
    # ------------------------------------------------------------------
    # Pattern
    # ------------------------------------------------------------------
    #

    async def keys(
        self,
        pattern: str,
    ) -> list[str]:

        results = []

        async for key in self.redis.scan_iter(
            match=pattern,
        ):
            results.append(key)

        return results

    async def delete_pattern(
        self,
        pattern: str,
    ) -> int:

        keys = await self.keys(pattern)

        if not keys:
            return 0

        return await self.delete(*keys)

    #
    # ------------------------------------------------------------------
    # Lock
    # ------------------------------------------------------------------
    #

    @asynccontextmanager
    async def lock(
        self,
        name: str,
        timeout: int = 60,
    ):

        lock = Lock(
            self.redis,
            name,
            timeout=timeout,
        )

        await lock.acquire()

        try:
            yield

        finally:
            if lock.owned():
                await lock.release()

    #
    # ------------------------------------------------------------------
    # Utils
    # ------------------------------------------------------------------
    #

    @staticmethod
    def hash(
        value: str,
    ) -> str:

        return hashlib.sha256(
            value.encode()
        ).hexdigest()

    async def flush(self) -> None:

        await self.redis.flushdb()

    #
    # ------------------------------------------------------------------
    # Property
    # ------------------------------------------------------------------
    #

    @property
    def redis(self) -> Redis:

        if self._redis is None:
            raise RuntimeError(
                "Cache has not been initialized."
            )

        return self._redis