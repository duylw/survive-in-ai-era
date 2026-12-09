from arq import create_pool
from arq.connections import ArqRedis, RedisSettings

from app.core.config import Settings


def get_redis_settings(app_settings: Settings) -> RedisSettings:
    """Parse Redis DSN into ARQ RedisSettings."""
    return RedisSettings.from_dsn(app_settings.redis_url)


async def create_arq_pool(app_settings: Settings) -> ArqRedis:
    """Create an ARQ Redis pool for enqueueing background jobs."""
    return await create_pool(get_redis_settings(app_settings))


async def close_arq_pool(pool: ArqRedis) -> None:
    """Close the ARQ Redis pool cleanly on shutdown."""
    await pool.aclose()
