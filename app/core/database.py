import asyncpg

from app.core.config import Settings


async def create_db_pool(app_settings: Settings) -> asyncpg.Pool:
    """Create an asyncpg connection pool bounded by configured min/max sizes."""
    return await asyncpg.create_pool(
        dsn=app_settings.database_url,
        min_size=app_settings.database_pool_min,
        max_size=app_settings.database_pool_max,
        command_timeout=10.0,
    )


async def close_db_pool(pool: asyncpg.Pool) -> None:
    """Close the asyncpg connection pool cleanly on shutdown."""
    await pool.close()
