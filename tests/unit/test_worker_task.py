import json
from uuid import uuid4

import pytest
from arq import Retry

from app.schemas.job import JobCreate, JobStatus
from app.workers.tasks import DLQ_REDIS_KEY, process_job
from tests.conftest import FakeRedis, InMemoryJobRepository


async def test_process_job_completes_and_skips_duplicate_run(
    job_repo: InMemoryJobRepository,
    fake_redis: FakeRedis,
) -> None:
    job_id = uuid4()
    await job_repo.try_create_job(
        job_id=job_id,
        idempotency_key="worker-ok",
        request_hash="hash",
        payload=JobCreate(
            document_text="Async worker pipeline",
            metadata={"simulate_delay_seconds": 0},
        ),
    )
    ctx = {"job_repo": job_repo, "redis": fake_redis, "job_try": 1, "max_tries": 3}

    first_res = await process_job(ctx, str(job_id))
    assert first_res["status"] == "completed"

    stored = await job_repo.get_by_id(job_id)
    assert stored is not None
    assert stored.status == JobStatus.COMPLETED
    assert stored.result is not None
    assert stored.result["word_count"] == 3

    # Re-running the same job_id must be a no-op (idempotent guard).
    second_res = await process_job(ctx, str(job_id))
    assert second_res["status"] == "already_completed"


async def test_process_job_retries_with_exponential_backoff_then_moves_to_dlq(
    job_repo: InMemoryJobRepository,
    fake_redis: FakeRedis,
) -> None:
    job_id = uuid4()
    await job_repo.try_create_job(
        job_id=job_id,
        idempotency_key="worker-fail",
        request_hash="hash",
        payload=JobCreate(
            document_text="Will fail",
            metadata={"simulate_error": True},
        ),
    )

    with pytest.raises(Retry):
        await process_job(
            {"job_repo": job_repo, "redis": fake_redis, "job_try": 1, "max_tries": 3},
            str(job_id),
        )

    final_res = await process_job(
        {"job_repo": job_repo, "redis": fake_redis, "job_try": 3, "max_tries": 3},
        str(job_id),
    )
    assert final_res["status"] == "dead_letter"

    stored = await job_repo.get_by_id(job_id)
    assert stored is not None
    assert stored.status == JobStatus.FAILED
    assert stored.error_message is not None

    dlq_items = fake_redis.lists[DLQ_REDIS_KEY]
    assert len(dlq_items) == 1
    assert json.loads(dlq_items[0])["job_id"] == str(job_id)
