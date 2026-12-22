import asyncio
import json
import logging
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from arq import Retry

from app.core.config import settings
from app.core.logging import job_id_var
from app.schemas.job import JobStatus
from app.services.protocols import JobRepository

logger = logging.getLogger(__name__)

DLQ_REDIS_KEY = "dlq:jobs"


async def _run_document_task(payload: dict[str, Any]) -> dict[str, Any]:
    """Week 1 async placeholder for document processing (replaced by LLM Gateway in W3)."""
    metadata = payload.get("metadata") or {}
    if metadata.get("simulate_error"):
        raise RuntimeError("Simulated worker failure requested via metadata.simulate_error")

    delay = float(metadata.get("simulate_delay_seconds", 0.1))
    await asyncio.sleep(min(max(delay, 0.0), 10.0))

    text = str(payload.get("document_text", ""))
    task_type = str(payload.get("task_type", "summarize"))
    return {
        "task_type": task_type,
        "char_count": len(text),
        "word_count": len(text.split()),
        "preview": text[:120],
    }


async def process_job(ctx: dict[str, Any], job_id_str: str) -> dict[str, Any]:
    """Idempotent ARQ worker task with exponential backoff and lightweight DLQ."""
    repo: JobRepository = ctx["job_repo"]
    redis = ctx.get("redis")
    job_try = int(ctx.get("job_try", 1))
    max_tries = int(ctx.get("max_tries", settings.arq_max_tries))
    job_id = UUID(job_id_str)
    log_token = job_id_var.set(job_id_str)

    try:
        job = await repo.get_by_id(job_id)
        if job is None:
            logger.warning("Skipping missing job_id=%s", job_id)
            return {"status": "missing"}

        if job.status == JobStatus.COMPLETED:
            logger.info("Idempotent skip for already completed job_id=%s", job_id)
            return {"status": "already_completed"}

        await repo.mark_processing(job_id, attempts=job_try)

        try:
            output = await _run_document_task(job.payload)
            await repo.complete_job(job_id, output=output, model_used=settings.llm_provider)
            return {"status": "completed", "job_id": job_id_str}
        except Exception as exc:
            if job_try < max_tries:
                defer_seconds = 2**job_try
                logger.warning(
                    "Job %s failed on try %s/%s (%s); retrying in %ss",
                    job_id,
                    job_try,
                    max_tries,
                    exc,
                    defer_seconds,
                )
                raise Retry(defer=defer_seconds) from exc

            error_message = f"{type(exc).__name__}: {exc}"
            logger.error("Job %s exhausted %s retries; moving to DLQ: %s", job_id, max_tries, exc)
            await repo.fail_job(job_id, error_message=error_message)

            if redis is not None:
                dlq_entry = json.dumps(
                    {
                        "job_id": job_id_str,
                        "attempts": job_try,
                        "error": error_message,
                        "failed_at": datetime.now(UTC).isoformat(),
                    }
                )
                await redis.rpush(DLQ_REDIS_KEY, dlq_entry)

            return {"status": "dead_letter", "job_id": job_id_str}
    finally:
        job_id_var.reset(log_token)
