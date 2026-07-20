import time
import inspect
import logging
from functools import wraps

logger = logging.getLogger(__name__)


def _caller_name() -> str:
    frame = inspect.currentframe()

    try:
        # currentframe() -> _caller_name
        # f_back         -> sync_wrapper / async_wrapper
        # f_back         -> decorated function caller
        frame = frame.f_back.f_back

        if frame is None:
            return "<module>"

        return frame.f_code.co_qualname

    finally:
        del frame


def measure_time(label: str | None = None):

    def decorator(func):

        if inspect.iscoroutinefunction(func):

            @wraps(func)
            async def async_wrapper(*args, **kwargs):

                caller = _caller_name()
                start = time.perf_counter()

                try:
                    return await func(*args, **kwargs)

                finally:
                    elapsed = time.perf_counter() - start
                    stage = label or func.__qualname__

                    logger.info(
                        f"[TIME] {caller} -> {stage:<35} {elapsed:.4f} sec"
                    )

            return async_wrapper

        @wraps(func)
        def sync_wrapper(*args, **kwargs):

            caller = _caller_name()
            start = time.perf_counter()

            try:
                return func(*args, **kwargs)

            finally:
                elapsed = time.perf_counter() - start
                stage = label or func.__qualname__

                logger.info(
                    f"[TIME] {caller} -> {stage:<35} {elapsed:.4f} sec"
                )

        return sync_wrapper

    return decorator