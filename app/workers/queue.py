from uuid import UUID

from arq.connections import ArqRedis


class ArqJobQueue:
    """ARQ-backed implementation of the JobQueue protocol."""

    def __init__(self, redis: ArqRedis) -> None:
        self._redis = redis

    async def enqueue_job(self, job_id: UUID) -> None:
        job = await self._redis.enqueue_job("process_job", str(job_id))
        if job is None:
            raise RuntimeError(f"ARQ returned None when enqueueing job {job_id}.")
