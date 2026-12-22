import os
from collections.abc import AsyncIterator
from pathlib import Path

import asyncpg
import pytest
import redis.asyncio as aioredis

DEFAULT_DB_URL = "postgresql://postgres:postgres@127.0.0.1:5432/taroadmap"
DEFAULT_REDIS_URL = "redis://127.0.0.1:6379/0"
MIGRATION_SQL = (
    Path(__file__).resolve().parents[2]
    / "app"
    / "repositories"
    / "migrations"
    / "001_init_jobs.sql"
)


def _strict_mode() -> bool:
    return os.getenv("RUN_INTEGRATION_TESTS") == "1"


@pytest.fixture
async def pg_pool() -> AsyncIterator[asyncpg.Pool]:
    """Connect to real PostgreSQL; skip cleanly if local Docker DB is offline."""
    dsn = os.getenv("TEST_DATABASE_URL", DEFAULT_DB_URL)
    try:
        pool = await asyncpg.create_pool(dsn=dsn, min_size=2, max_size=20, timeout=2.0)
    except Exception as exc:
        if _strict_mode():
            raise
        pytest.skip(f"PostgreSQL not reachable at {dsn}: {exc}")

    schema_sql = MIGRATION_SQL.read_text(encoding="utf-8")
    async with pool.acquire() as conn:
        await conn.execute(schema_sql)

    try:
        yield pool
    finally:
        await pool.close()


@pytest.fixture
async def redis_client() -> AsyncIterator[aioredis.Redis]:
    """Connect to real Redis; skip cleanly if local Docker Redis is offline."""
    url = os.getenv("TEST_REDIS_URL", DEFAULT_REDIS_URL)
    client = aioredis.from_url(url, socket_connect_timeout=2.0, decode_responses=True)
    try:
        await client.ping()
    except Exception as exc:
        await client.aclose()
        if _strict_mode():
            raise
        pytest.skip(f"Redis not reachable at {url}: {exc}")

    try:
        yield client
    finally:
        await client.aclose()
