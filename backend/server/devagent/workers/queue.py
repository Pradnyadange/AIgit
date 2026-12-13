"""Task dispatcher with RQ (Redis) and FastAPI BackgroundTasks fallback."""
from __future__ import annotations

from typing import Any, Callable

from fastapi import BackgroundTasks

from ..config import get_settings


class TaskDispatcher:
    """Enqueues background jobs to RQ when REDIS_URL is set, else BackgroundTasks."""

    def enqueue(
        self,
        func: Callable[..., Any],
        *args: Any,
        background_tasks: BackgroundTasks | None = None,
        **kwargs: Any,
    ) -> str:
        settings = get_settings()
        if settings.REDIS_URL:
            try:
                from redis import Redis  # type: ignore[import-untyped]
                from rq import Queue  # type: ignore[import-untyped]

                conn = Redis.from_url(settings.REDIS_URL)
                q = Queue("devagent", connection=conn)
                job = q.enqueue(func, *args, **kwargs, job_timeout=600)
                return str(job.id)
            except ImportError:
                pass
        if background_tasks is not None:
            background_tasks.add_task(func, *args, **kwargs)
            return "background-task"
        raise RuntimeError("No task backend available (set REDIS_URL or pass BackgroundTasks)")


dispatcher = TaskDispatcher()
