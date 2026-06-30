import time
from functools import wraps


def measure_time(label: str | None = None):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start = time.perf_counter()

            try:
                return func(*args, **kwargs)
            finally:
                elapsed = time.perf_counter() - start

                stage = label if label else func.__name__
                print(f"[TIME] {stage:<35} {elapsed:.4f} sec")

        return wrapper

    return decorator