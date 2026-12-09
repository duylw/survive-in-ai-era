import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes.health import router as health_router
from app.api.routes.jobs import router as jobs_router
from app.core.config import settings
from app.core.database import close_db_pool, create_db_pool
from app.core.redis import close_arq_pool, create_arq_pool

logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage DB and Redis pools across startup and graceful SIGTERM shutdown."""
    logger.info("Starting API pools (env=%s)", settings.app_env)
    app.state.db_pool = await create_db_pool(settings)
    app.state.arq_pool = await create_arq_pool(settings)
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
        version="0.1.0",
        lifespan=lifespan,
    )
    app.include_router(health_router)
    app.include_router(jobs_router)
    return app


app = create_app()
