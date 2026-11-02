from core.config import settings

from .noop import NoOpTracing
from .opik import OpikTracing


def create_tracing():

    if settings.enable_tracing:
        return OpikTracing()

    return NoOpTracing()
