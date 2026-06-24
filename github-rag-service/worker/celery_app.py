import kombu.transport.redis as redis_transport
import celery.backends.redis as celery_redis_backend

from celery import Celery

from core.config import settings


def _patch_redis_clients_for_legacy_servers() -> None:
    """Redis < 6 lacks RESP3 HELLO; redis-py 8 defaults to protocol 3."""

    original_connparams = redis_transport.Channel._connparams

    def _connparams(self, asynchronous=False):
        params = original_connparams(self, asynchronous=asynchronous)
        params["protocol"] = 2
        return params

    redis_transport.Channel._connparams = _connparams

    original_backend_init = celery_redis_backend.RedisBackend.__init__

    def _backend_init(self, *args, **kwargs):
        original_backend_init(self, *args, **kwargs)
        self.connparams["protocol"] = 2

    celery_redis_backend.RedisBackend.__init__ = _backend_init


_patch_redis_clients_for_legacy_servers()

celery_app = Celery(
    "github_rag_service",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["worker.tasks.repository_tasks"],
)

celery_app.conf.update(
    task_track_started=True,
    worker_prefetch_multiplier=1,
    task_acks_late=True,

    task_time_limit=7200,
    task_soft_time_limit=7000,

    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
)
