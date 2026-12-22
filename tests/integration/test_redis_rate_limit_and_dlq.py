import asyncio
import json
from uuid import uuid4

import asyncpg
import redis.asyncio as aioredis

from app.api.middleware.rate_limit import RedisRateLimiter
from app.repositories.job_repository import PostgresJobRepository
from app.schemas.job import JobCreate, JobStatus
from app.services.job_service import compute_request_hash
from app.workers.tasks import DLQ_REDIS_KEY, process_job


async def test_redis_rate_limiter_atomic_burst(redis_client: aioredis.Redis) -> None:
    """12 simultaneous calls against limit=5 must allow exactly 5 and reject 7."""
    bucket_key = f"it-burst-{uuid4()}"
    limiter = RedisRateLimiter(redis_client, limit=5, window_seconds=30)

    try:
        decisions = await asyncio.gather(*(limiter.check(bucket_key) for _ in range(12)))
        allowed = [d for d in decisions if d.allowed]
        blocked = [d for d in decisions if not d.allowed]

        assert len(allowed) == 5
        assert len(blocked) == 7
        assert all(d.retry_after_seconds >= 1 for d in blocked)
    finally:
        await redis_client.delete(f"ratelimit:{bucket_key}")


async def test_worker_exhausted_job_persists_to_real_postgres_and_redis_dlq(
    pg_pool: asyncpg.Pool,
    redis_client: aioredis.Redis,
) -> None:
    """Final worker failure writes status='failed' to Postgres and appends to Redis dlq:jobs."""
    repo = PostgresJobRepository(pg_pool)
    job_id = uuid4()
    idem_key = f"it-dlq-{uuid4()}"
    payload = JobCreate(
        document_text="Trigger real DLQ",
        task_type="classify",
        metadata={"simulate_error": True},
    )
    await repo.try_create_job(
        job_id=job_id,
        idempotency_key=idem_key,
        request_hash=compute_request_hash(payload),
        payload=payload,
    )

    try:
        ctx = {"job_repo": repo, "redis": redis_client, "job_try": 3, "max_tries": 3}
        outcome = await process_job(ctx, str(job_id))
        assert outcome["status"] == "dead_letter"

        stored = await repo.get_by_id(job_id)
        assert stored is not None
        assert stored.status == JobStatus.FAILED
        assert stored.error_message is not None

        raw_entries = await redis_client.lrange(DLQ_REDIS_KEY, -5, -1)
        matching = [json.loads(item) for item in raw_entries if str(job_id) in item]
        assert len(matching) == 1
        assert matching[0]["attempts"] == 3
    finally:
        await repo.delete_job(job_id)
        # Remove only our test entry from dlq:jobs without wiping other developer records.
        entries = await redis_client.lrange(DLQ_REDIS_KEY, 0, -1)
        for raw in entries:
            if str(job_id) in raw:
                await redis_client.lrem(DLQ_REDIS_KEY, 0, raw)
