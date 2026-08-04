import logging

from openai import (
    APIConnectionError,
    APITimeoutError,
    RateLimitError,
    InternalServerError,
)

from sqlalchemy.exc import (
    DBAPIError,
    DisconnectionError,
    OperationalError,
    TimeoutError as SQLAlchemyTimeoutError,
)

from redis.exceptions import (
    ConnectionError as RedisConnectionError,
    TimeoutError as RedisTimeoutError,
)

from httpx import (
    ConnectError,
    ReadTimeout,
    WriteTimeout,
    PoolTimeout,
)

from qdrant_client.http.exceptions import (
    ResponseHandlingException,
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