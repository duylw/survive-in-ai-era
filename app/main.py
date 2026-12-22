import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.middleware.rate_limit import RateLimitMiddleware, RedisRateLimiter
from app.api.middleware.request_id import RequestIdMiddleware
from app.api.routes.health import router as health_router
from app.api.routes.jobs import router as jobs_router
from app.api.routes.stream import router as stream_router
from app.core.config import settings
from app.core.database import close_db_pool, create_db_pool
from app.core.logging import configure_logging
from app.core.redis import close_arq_pool, create_arq_pool

configure_logging(level=settings.log_level, json_logs=settings.json_logs)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage DB, Redis, rate limiter, and concurrency pools across startup and SIGTERM."""
    logger.info("Starting API pools (env=%s)", settings.app_env)
    app.state.db_pool = await create_db_pool(settings)
    app.state.arq_pool = await create_arq_pool(settings)
    app.state.stream_semaphore = asyncio.Semaphore(settings.max_concurrent_streams)
    if settings.rate_limit_enabled:
        app.state.rate_limiter = RedisRateLimiter(
            app.state.arq_pool,
            limit=settings.rate_limit_requests,
            window_seconds=settings.rate_limit_window_seconds,
        )
    else:
        app.state.rate_limiter = None

    try:
        yield
    finally:
        logger.info("Shutting down API pools gracefully...")
        await close_arq_pool(app.state.arq_pool)
        await close_db_pool(app.state.db_pool)
        logger.info("API shutdown complete.")


def create_app() -> FastAPI:
    """FastAPI application factory."""
    app = FastAPI(
        title="TARoadmap Async AI Service",
        version="0.2.0",
        lifespan=lifespan,
    )
    # Middleware order: Starlette runs the last-added middleware outermost.
    # Keep RequestIdMiddleware outside RateLimitMiddleware so 429s carry X-Request-ID.
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(RequestIdMiddleware)
    app.include_router(health_router)
    app.include_router(jobs_router)
    app.include_router(stream_router)
    return app


app = create_app()
