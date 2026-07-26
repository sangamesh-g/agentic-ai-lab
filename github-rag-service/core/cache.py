import hashlib
import json
import logging
from contextlib import asynccontextmanager
from typing import Any, Type, TypeVar
from enum import Enum
import asyncio
from pydantic import BaseModel
from redis.asyncio import Redis
from redis.asyncio.lock import Lock
from pathlib import Path

from core.config import settings

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)
from langchain_core.messages import BaseMessage
    

class CacheKeys:

    @staticmethod
    def hash(value: str) -> str:
        return hashlib.sha256(
            value.encode("utf-8")
        ).hexdigest()
    
    #
    # ------------------------------------------------------------------
    # Key builders
    # ------------------------------------------------------------------
    #
    @staticmethod
    def retrieval_key(
        repository_id: int,
        query: str,
        top_k: int,
    ) -> str:

        query_hash = CacheKeys.hash(query)

        return f"repo:{repository_id}:retrieval:{top_k}:{query_hash}"

    @staticmethod
    def llm_key(
        messages: list[BaseMessage],
        model: str,
    ) -> str:

        payload = json.dumps(
            CacheKeys.serialize_messages(messages),
            sort_keys=True,
            separators=(",", ":"),
        )

        return f"llm:{model}:{CacheKeys.hash(payload)}"

    @staticmethod
    def repository_pattern(
        repository_id: int,
    ) -> str:

        return f"repo:{repository_id}:*"

    @staticmethod
    def serialize_messages(
        messages: list[BaseMessage],
    ) -> list[dict]:

        return [
            message.model_dump(mode="json")
            for message in messages
        ]

class CacheNamespace(str, Enum):
    RETRIEVAL = "retrieval"
    LLM = "llm"
    FAKE_LLM = "fake_llm"


class Cache:

    def __init__(self) -> None:
        self._redis: Redis | None = None
        self._file_lock = asyncio.Lock()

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
        nx: bool = False,
        xx: bool = False,
    ) -> bool:

        ttl = ttl or settings.cache_default_ttl

        # XX — Only set if the key already exists
        # NX — Only set if the key does not exist
        return bool(
            await self.redis.set(
                key,
                value,
                ex=ttl,
                nx=nx,
                xx=xx,
            )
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

        ttl = ttl or settings.cache_default_ttl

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

            ttl = ttl or settings.cache_default_ttl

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


    async def delete_many(
        self,
        keys: list[str],
    ) -> int:

        if not keys:
            return 0

        return await self.redis.delete(*keys)

    async def delete_pattern(
        self,
        pattern: str,
    ) -> int:

        keys = await self.keys(pattern)

        return await self.delete_many(keys)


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

    async def clear_namespace(
        self,
        namespace: CacheNamespace,
    ) -> int:

        return await self.delete_pattern(
            f"{namespace.value}:*"
        )
    
    #
    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------
    #

    # repo:{repository_id}:retrieval:{top_k}:{sha256(query)}
    async def get_retrieval(
        self,
        repository_id: int,
        query: str,
        top_k: int,
        model: Type[T],
    ) -> T | None:

        key = CacheKeys.retrieval_key(
            repository_id=repository_id,
            query=query,
            top_k=top_k,
        )

        return await self.get_model(
            key,
            model,
        )


    async def set_retrieval(
        self,
        repository_id: int,
        query: str,
        top_k: int,
        value: BaseModel,
    ) -> bool:

        key = CacheKeys.retrieval_key(
            repository_id=repository_id,
            query=query,
            top_k=top_k,
        )

        return await self.set_model(
            key,
            value,
            ttl=settings.cache_retrieval_ttl,
        )


    async def invalidate_repository(
        self,
        repository_id: int,
    ) -> int:

        pattern = CacheKeys.repository_pattern(
            repository_id,
        )

        return await self.delete_pattern(pattern)


    #
    # ------------------------------------------------------------------
    # LLM
    # ------------------------------------------------------------------
    #

    # llm:{model}:{sha256(messages_json)}
    async def get_llm(
        self,
        messages: list[BaseMessage],
        model_name: str,
    ) -> str | None:

        key = CacheKeys.llm_key(
            messages=messages,
            model=model_name,
        )

        return await self.get(
            key,
        )


    async def set_llm(
        self,
        messages: list[BaseMessage],
        model_name: str,
        response: str,
    ) -> bool:

        key = CacheKeys.llm_key(
            messages=messages,
            model=model_name,
        )

        await self.append_llm_response(
            messages=messages,
            model_name=model_name,
            response=response,
        )

        return await self.set(
            key,
            response,
            ttl=settings.cache_llm_ttl,
        )


    #
    # ------------------------------------------------------------------
    # Fake LLM
    # ------------------------------------------------------------------
    #

    # fake_llm:llm:{model}:{sha256(messages_json)}
    async def get_fake_llm(
        self,
        messages: list[BaseMessage],
        model_name: str,
    ) -> str | None:

        key = (
            f"{CacheNamespace.FAKE_LLM.value}:"
            f"{CacheKeys.llm_key(messages, model_name)}"
        )

        return await self.get(
            key,
        )


    async def set_fake_llm(
        self,
        messages: list[BaseMessage],
        model_name: str,
        response: str,
    ) -> bool:

        key = (
            f"{CacheNamespace.FAKE_LLM.value}:"
            f"{CacheKeys.llm_key(messages, model_name)}"
        )

        return await self.set(
            key,
            response,
            ttl=settings.cache_fake_llm_ttl,
        )

    # in path,append records...
    # Currently stores: llm:{model}:{sha256(messages_json)}
    async def append_llm_response(
        self,
        *,
        messages: list[BaseMessage],
        model_name: str,
        response: str,
    ) -> None:

        key = CacheKeys.llm_key(
            messages=messages,
            model=model_name,
        )

        record = {
            "key": key,
            "model": model_name,
            "messages": CacheKeys.serialize_messages(messages),
            "response": response,
        }

        path = Path(settings.fake_llm_responses_file)

        path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        async with self._file_lock:

            with path.open(
                "a",
                encoding="utf-8",
            ) as f:

                f.write(
                    json.dumps(
                        record,
                        ensure_ascii=False,
                    )
                )

                f.write("\n")


    # reads llm response and set in cache as fake llm response
    async def load_fake_llm_responses(self) -> None:

        path = Path(settings.fake_llm_responses_file)

        if not path.exists():

            logger.info(
                "Fake LLM response file not found: %s",
                path,
            )

            return

        loaded = 0

        with path.open(
            "r",
            encoding="utf-8",
        ) as f:

            for line in f:

                line = line.strip()

                if not line:
                    continue

                record = json.loads(line)

                fake_key = (
                    f"{CacheNamespace.FAKE_LLM.value}:"
                    f"{record['key']}"
                )

                await self.set(
                    fake_key,
                    record["response"],
                    ttl=settings.cache_fake_llm_ttl,
                )

                loaded += 1

        logger.info(
            "Loaded %d fake LLM responses.",
            loaded,
        )

