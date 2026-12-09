from uuid import uuid4

import pytest

from app.schemas.job import JobCreate, JobStatus
from app.services.job_service import JobService
from app.services.protocols import (
    IdempotencyConflictError,
    JobNotFoundError,
    QueueUnavailableError,
)
from tests.conftest import FakeJobQueue, InMemoryJobRepository


async def test_submit_job_creates_and_enqueues_once(
    job_repo: InMemoryJobRepository,
    job_queue: FakeJobQueue,
) -> None:
    service = JobService(repo=job_repo, queue=job_queue)
    payload = JobCreate(document_text="Hello FastAPI async world", task_type="summarize")

    record, replayed = await service.submit_job(payload, idempotency_key="key-1")

    assert replayed is False
    assert record.status == JobStatus.PENDING
    assert job_queue.enqueued == [record.id]


async def test_submit_job_idempotent_replay_returns_existing_without_reenqueue(
    job_repo: InMemoryJobRepository,
    job_queue: FakeJobQueue,
) -> None:
    service = JobService(repo=job_repo, queue=job_queue)
    payload = JobCreate(document_text="Same payload", task_type="extract")

    first, replayed_1 = await service.submit_job(payload, idempotency_key="key-dup")
    second, replayed_2 = await service.submit_job(payload, idempotency_key="key-dup")

    assert replayed_1 is False
    assert replayed_2 is True
    assert second.id == first.id
    assert len(job_queue.enqueued) == 1


async def test_submit_job_raises_conflict_when_key_reused_with_different_payload(
    job_repo: InMemoryJobRepository,
    job_queue: FakeJobQueue,
) -> None:
    service = JobService(repo=job_repo, queue=job_queue)

    await service.submit_job(
        JobCreate(document_text="Payload A"),
        idempotency_key="key-conflict",
    )

    with pytest.raises(IdempotencyConflictError):
        await service.submit_job(
            JobCreate(document_text="Payload B"),
            idempotency_key="key-conflict",
        )


async def test_submit_job_rolls_back_row_when_queue_fails(
    job_repo: InMemoryJobRepository,
) -> None:
    failing_queue = FakeJobQueue(should_fail=True)
    service = JobService(repo=job_repo, queue=failing_queue)
    payload = JobCreate(document_text="Retry after Redis recovers")

    with pytest.raises(QueueUnavailableError):
        await service.submit_job(payload, idempotency_key="key-retry")

    # Key should not be stuck after queue failure: retrying with working queue succeeds.
    working_service = JobService(repo=job_repo, queue=FakeJobQueue())
    record, replayed = await working_service.submit_job(payload, idempotency_key="key-retry")
    assert replayed is False
    assert record.status == JobStatus.PENDING


async def test_get_job_not_found_raises(
    job_repo: InMemoryJobRepository,
    job_queue: FakeJobQueue,
) -> None:
    service = JobService(repo=job_repo, queue=job_queue)

    with pytest.raises(JobNotFoundError):
        await service.get_job(uuid4())
