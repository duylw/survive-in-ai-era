import logging
from typing import Any

from app.core.config import settings
from app.core.database import close_db_pool, create_db_pool
from app.core.logging import configure_logging
from app.core.redis import get_redis_settings
from app.repositories.job_repository import PostgresJobRepository
from app.workers.tasks import process_job

configure_logging(level=settings.log_level, json_logs=settings.json_logs)
logger = logging.getLogger(__name__)


async def startup(ctx: dict[str, Any]) -> None:
    """Initialize shared asyncpg pool and repository on worker startup."""
    pool = await create_db_pool(settings)
    ctx["db_pool"] = pool
    ctx["job_repo"] = PostgresJobRepository(pool)
    ctx["max_tries"] = settings.arq_max_tries
    logger.info("ARQ worker started (max_tries=%s)", settings.arq_max_tries)


async def shutdown(ctx: dict[str, Any]) -> None:
    """Close shared DB pool cleanly on SIGTERM / SIGINT."""
    pool = ctx.get("db_pool")
    if pool is not None:
        await close_db_pool(pool)
    logger.info("ARQ worker shut down cleanly.")


class WorkerSettings:
    """ARQ worker configuration."""

    functions = [process_job]
    on_startup = startup
    on_shutdown = shutdown
    redis_settings = get_redis_settings(settings)
    max_tries = settings.arq_max_tries
    job_timeout = settings.arq_job_timeout_seconds
    job_completion_wait = settings.arq_shutdown_grace_seconds
    retry_jobs = True
