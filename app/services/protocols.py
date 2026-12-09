from typing import Any, Protocol
from uuid import UUID

from app.schemas.job import JobCreate, JobRecord


class JobNotFoundError(Exception):
    """Raised when a requested job does not exist."""


class IdempotencyConflictError(Exception):
    """Raised when an Idempotency-Key is reused with a different request payload."""


class QueueUnavailableError(Exception):
    """Raised when enqueueing a job to the background queue fails."""


class JobRepository(Protocol):
    """Persistence contract for job lifecycle and idempotency operations."""

    async def try_create_job(
        self,
        *,
        job_id: UUID,
        idempotency_key: str,
        request_hash: str,
        payload: JobCreate,
    ) -> tuple[JobRecord, bool]:
        """Atomically create a job if the idempotency_key is new.

        Returns (record, created) where created=False means the key already existed.
        """
        ...

    async def get_by_id(self, job_id: UUID) -> JobRecord | None:
        """Fetch a job and its result (if completed) by ID."""
        ...

    async def mark_processing(self, job_id: UUID, attempts: int) -> None:
        """Transition a job to processing and record the attempt count."""
        ...

    async def complete_job(
        self,
        job_id: UUID,
        *,
        output: dict[str, Any],
        model_used: str,
    ) -> None:
        """Idempotently store the job result and mark the job as completed."""
        ...

    async def fail_job(self, job_id: UUID, *, error_message: str) -> None:
        """Mark a job as permanently failed with the final error message."""
        ...

    async def delete_job(self, job_id: UUID) -> None:
        """Delete a job record (used to roll back on queue dispatch failure)."""
        ...


class JobQueue(Protocol):
    """Background queue contract decoupling services from ARQ/Redis."""

    async def enqueue_job(self, job_id: UUID) -> None:
        """Schedule a job for asynchronous worker execution."""
        ...
