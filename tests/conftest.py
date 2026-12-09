from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import pytest

from app.schemas.job import JobCreate, JobRecord, JobStatus


class InMemoryJobRepository:
    """In-memory JobRepository fake for fast zero-DB unit tests (DIP)."""

    def __init__(self) -> None:
        self._jobs: dict[UUID, JobRecord] = {}
        self._by_key: dict[str, UUID] = {}

    async def try_create_job(
        self,
        *,
        job_id: UUID,
        idempotency_key: str,
        request_hash: str,
        payload: JobCreate,
    ) -> tuple[JobRecord, bool]:
        existing_id = self._by_key.get(idempotency_key)
        if existing_id is not None:
            return self._jobs[existing_id], False

        now = datetime.now(UTC)
        record = JobRecord(
            id=job_id,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            payload=payload.model_dump(mode="json"),
            status=JobStatus.PENDING,
            created_at=now,
            updated_at=now,
        )
        self._jobs[job_id] = record
        self._by_key[idempotency_key] = job_id
        return record, True

    async def get_by_id(self, job_id: UUID) -> JobRecord | None:
        return self._jobs.get(job_id)

    async def mark_processing(self, job_id: UUID, attempts: int) -> None:
        job = self._jobs[job_id]
        self._jobs[job_id] = job.model_copy(
            update={
                "status": JobStatus.PROCESSING,
                "attempts": attempts,
                "updated_at": datetime.now(UTC),
            }
        )

    async def complete_job(
        self,
        job_id: UUID,
        *,
        output: dict[str, Any],
        model_used: str,
    ) -> None:
        job = self._jobs[job_id]
        self._jobs[job_id] = job.model_copy(
            update={
                "status": JobStatus.COMPLETED,
                "error_message": None,
                "result": output,
                "updated_at": datetime.now(UTC),
            }
        )

    async def fail_job(self, job_id: UUID, *, error_message: str) -> None:
        job = self._jobs[job_id]
        self._jobs[job_id] = job.model_copy(
            update={
                "status": JobStatus.FAILED,
                "error_message": error_message,
                "updated_at": datetime.now(UTC),
            }
        )

    async def delete_job(self, job_id: UUID) -> None:
        job = self._jobs.pop(job_id, None)
        if job is not None:
            self._by_key.pop(job.idempotency_key, None)


class FakeJobQueue:
    """In-memory JobQueue fake recording enqueued job IDs."""

    def __init__(self, *, should_fail: bool = False) -> None:
        self.enqueued: list[UUID] = []
        self.should_fail = should_fail

    async def enqueue_job(self, job_id: UUID) -> None:
        if self.should_fail:
            raise ConnectionError("Redis unavailable")
        self.enqueued.append(job_id)


class FakeRedis:
    """Minimal Redis list fake for verifying DLQ writes."""

    def __init__(self) -> None:
        self.lists: dict[str, list[str]] = {}

    async def rpush(self, key: str, value: str) -> int:
        bucket = self.lists.setdefault(key, [])
        bucket.append(value)
        return len(bucket)


@pytest.fixture
def job_repo() -> InMemoryJobRepository:
    return InMemoryJobRepository()


@pytest.fixture
def job_queue() -> FakeJobQueue:
    return FakeJobQueue()


@pytest.fixture
def fake_redis() -> FakeRedis:
    return FakeRedis()
