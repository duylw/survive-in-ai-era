import hashlib
import json
from uuid import UUID, uuid4

from app.schemas.job import JobCreate, JobRecord
from app.services.protocols import (
    IdempotencyConflictError,
    JobNotFoundError,
    JobQueue,
    JobRepository,
    QueueUnavailableError,
)


def compute_request_hash(payload: JobCreate) -> str:
    """Compute a deterministic SHA-256 hash for idempotency payload comparison."""
    canonical = json.dumps(payload.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class JobService:
    """Orchestrates idempotent job submission and status retrieval."""

    def __init__(self, repo: JobRepository, queue: JobQueue) -> None:
        self._repo = repo
        self._queue = queue

    async def submit_job(
        self,
        payload: JobCreate,
        *,
        idempotency_key: str,
    ) -> tuple[JobRecord, bool]:
        """Create and enqueue a job once per idempotency key.

        Returns (job_record, replayed) so the API can signal idempotent replays.
        """
        request_hash = compute_request_hash(payload)
        job_id = uuid4()

        record, created = await self._repo.try_create_job(
            job_id=job_id,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            payload=payload,
        )

        if not created:
            if record.request_hash != request_hash:
                raise IdempotencyConflictError(
                    "Idempotency-Key was already used with a different payload."
                )
            return record, True

        try:
            await self._queue.enqueue_job(record.id)
        except Exception as exc:
            # Avoid leaving an unqueued pending row blocking future retries for this key.
            await self._repo.delete_job(record.id)
            raise QueueUnavailableError("Failed to enqueue job.") from exc

        return record, False

    async def get_job(self, job_id: UUID) -> JobRecord:
        """Retrieve a job by ID or raise JobNotFoundError."""
        record = await self._repo.get_by_id(job_id)
        if record is None:
            raise JobNotFoundError(f"Job {job_id} not found.")
        return record
