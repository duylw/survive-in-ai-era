import asyncio
from uuid import uuid4

import asyncpg

from app.repositories.job_repository import PostgresJobRepository
from app.schemas.job import JobCreate, JobStatus
from app.services.job_service import compute_request_hash


async def test_postgres_idempotency_race_condition_allows_only_one_winner(
    pg_pool: asyncpg.Pool,
) -> None:
    """Fire 15 simultaneous inserts with the same key; Postgres must pick exactly 1 winner."""
    repo = PostgresJobRepository(pg_pool)
    shared_key = f"it-race-{uuid4()}"
    payload = JobCreate(document_text="Concurrent idempotency test", task_type="summarize")
    req_hash = compute_request_hash(payload)

    async def attempt() -> tuple[str, bool]:
        record, created = await repo.try_create_job(
            job_id=uuid4(),
            idempotency_key=shared_key,
            request_hash=req_hash,
            payload=payload,
        )
        return str(record.id), created

    try:
        results = await asyncio.gather(*(attempt() for _ in range(15)))
        winners = [job_id for job_id, created in results if created]
        replays = [job_id for job_id, created in results if not created]

        assert len(winners) == 1
        assert len(replays) == 14
        assert set(replays) == {winners[0]}
    finally:
        async with pg_pool.acquire() as conn:
            await conn.execute("DELETE FROM jobs WHERE idempotency_key = $1", shared_key)


async def test_postgres_complete_job_is_idempotent_under_duplicate_writes(
    pg_pool: asyncpg.Pool,
) -> None:
    """Completing the same job twice concurrently must not fail or duplicate results."""
    repo = PostgresJobRepository(pg_pool)
    job_id = uuid4()
    idem_key = f"it-complete-{uuid4()}"
    payload = JobCreate(document_text="Duplicate completion guard", task_type="extract")

    await repo.try_create_job(
        job_id=job_id,
        idempotency_key=idem_key,
        request_hash=compute_request_hash(payload),
        payload=payload,
    )

    try:
        await asyncio.gather(
            repo.complete_job(job_id, output={"summary": "v1"}, model_used="mock"),
            repo.complete_job(job_id, output={"summary": "v1"}, model_used="mock"),
        )
        stored = await repo.get_by_id(job_id)
        assert stored is not None
        assert stored.status == JobStatus.COMPLETED
        assert stored.result == {"summary": "v1"}
    finally:
        await repo.delete_job(job_id)
