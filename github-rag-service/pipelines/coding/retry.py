import logging

from httpx import (
    ConnectError,
    PoolTimeout,
    ReadTimeout,
    WriteTimeout,
)
from openai import (
    APIConnectionError,
    APITimeoutError,
    InternalServerError,
    RateLimitError,
)
from qdrant_client.http.exceptions import (
    ResponseHandlingException,
)
from redis.exceptions import (
    ConnectionError as RedisConnectionError,
)
from redis.exceptions import (
    TimeoutError as RedisTimeoutError,
)
from sqlalchemy.exc import (
    DBAPIError,
    DisconnectionError,
    OperationalError,
)
from sqlalchemy.exc import (
    TimeoutError as SQLAlchemyTimeoutError,
)

logger = logging.getLogger(__name__)


def is_retryable(
    exc: Exception,
) -> bool:
    """
    Returns True only for transient infrastructure failures.

    Safe to retry:
        - temporary network issues
        - provider timeouts
        - rate limits
        - temporary DB disconnects
        - redis disconnects
        - qdrant transport failures

    Never retry:
        - validation errors
        - business logic
        - file edit failures
        - coding bugs
        - syntax errors
    """

    #
    # OpenAI
    #
    if isinstance(
        exc,
        (
            APIConnectionError,
            APITimeoutError,
            RateLimitError,
            InternalServerError,
        ),
    ):
        return True

    #
    # SQLAlchemy
    #
    if isinstance(
        exc,
        (
            OperationalError,
            DisconnectionError,
            SQLAlchemyTimeoutError,
        ),
    ):
        return True

    #
    # DBAPI may wrap disconnects.
    #
    if isinstance(exc, DBAPIError):
        if exc.connection_invalidated:
            return True

        return False

    #
    # Redis
    #
    if isinstance(
        exc,
        (
            RedisConnectionError,
            RedisTimeoutError,
        ),
    ):
        return True

    #
    # HTTP
    #
    if isinstance(
        exc,
        (
            ConnectError,
            ReadTimeout,
            WriteTimeout,
            PoolTimeout,
        ),
    ):
        return True

    #
    # Qdrant
    #
    if isinstance(
        exc,
        ResponseHandlingException,
    ):
        return True

    #
    # asyncio timeout
    #
    if isinstance(
        exc,
        TimeoutError,
    ):
        return True

    #
    # OS network errors
    #
    if isinstance(
        exc,
        ConnectionError,
    ):
        return True

    #
    # Everything else
    #
    return False
