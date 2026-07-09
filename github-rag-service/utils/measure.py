import time
import inspect
from functools import wraps
import logging

logger = logging.getLogger(__name__)

def measure_time(label: str | None = None):

    def decorator(func):

        if inspect.iscoroutinefunction(func):

            @wraps(func)
            async def async_wrapper(*args, **kwargs):

                start = time.perf_counter()

                try:
                    return await func(*args, **kwargs)

                finally:
                    elapsed = (
                        time.perf_counter() - start
                    )

                    stage = (
                        label or func.__name__
                    )

                    logger.info(
                        f"[TIME] {stage:<35} {elapsed:.4f} sec"
                    )

            return async_wrapper

        @wraps(func)
        def sync_wrapper(*args, **kwargs):

            start = time.perf_counter()

            try:
                return func(*args, **kwargs)

            finally:
                elapsed = (
                    time.perf_counter() - start
                )

                stage = (
                    label or func.__name__
                )

                logger.info(
                    f"[TIME] {stage:<35} {elapsed:.4f} sec"
                )

        return sync_wrapper

    return decorator