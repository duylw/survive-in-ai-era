import json
from typing import Any
from uuid import UUID

import asyncpg

from app.schemas.job import JobCreate, JobRecord, JobStatus


def _row_to_job_record(row: asyncpg.Record) -> JobRecord:
    payload = row["payload"]
    if isinstance(payload, str):
        payload = json.loads(payload)

    output = row["output"] if "output" in row else None
    if isinstance(output, str):
        output = json.loads(output)

    return JobRecord(
        id=row["id"],
        idempotency_key=row["idempotency_key"],
        request_hash=row["request_hash"],
        payload=payload,
        status=JobStatus(row["status"]),
        attempts=row["attempts"],
        error_message=row["error_message"],
        result=output,
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


class PostgresJobRepository:
    """PostgreSQL implementation of JobRepository backed by asyncpg."""

    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def try_create_job(
        self,
        *,
        job_id: UUID,
        idempotency_key: str,
        request_hash: str,
        payload: JobCreate,
    ) -> tuple[JobRecord, bool]:
        payload_json = json.dumps(payload.model_dump(mode="json"))

        insert_sql = """
            INSERT INTO jobs (id, idempotency_key, request_hash, payload, status)
            VALUES ($1, $2, $3, $4::jsonb, $5)
            ON CONFLICT (idempotency_key) DO NOTHING
            RETURNING id, idempotency_key, request_hash, payload, status,
                      attempts, error_message, created_at, updated_at
        """
        select_sql = """
            SELECT j.id, j.idempotency_key, j.request_hash, j.payload, j.status,
                   j.attempts, j.error_message, r.output, j.created_at, j.updated_at
            FROM jobs j
            LEFT JOIN results r ON r.job_id = j.id
            WHERE j.idempotency_key = $1
        """

        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                insert_sql,
                job_id,
                idempotency_key,
                request_hash,
                payload_json,
                JobStatus.PENDING.value,
            )
            if row is not None:
                return _row_to_job_record(row), True

            existing = await conn.fetchrow(select_sql, idempotency_key)
            if existing is None:
                raise RuntimeError(
                    f"Job disappeared for idempotency_key={idempotency_key} after conflict."
                )
            return _row_to_job_record(existing), False

    async def get_by_id(self, job_id: UUID) -> JobRecord | None:
        sql = """
            SELECT j.id, j.idempotency_key, j.request_hash, j.payload, j.status,
                   j.attempts, j.error_message, r.output, j.created_at, j.updated_at
            FROM jobs j
            LEFT JOIN results r ON r.job_id = j.id
            WHERE j.id = $1
        """
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(sql, job_id)
        return _row_to_job_record(row) if row is not None else None

    async def mark_processing(self, job_id: UUID, attempts: int) -> None:
        sql = """
            UPDATE jobs
            SET status = $2, attempts = $3, updated_at = NOW()
            WHERE id = $1
        """
        async with self._pool.acquire() as conn:
            await conn.execute(sql, job_id, JobStatus.PROCESSING.value, attempts)

    async def complete_job(
        self,
        job_id: UUID,
        *,
        output: dict[str, Any],
        model_used: str,
    ) -> None:
        output_json = json.dumps(output)
        insert_result_sql = """
            INSERT INTO results (job_id, output, model_used)
            VALUES ($1, $2::jsonb, $3)
            ON CONFLICT (job_id) DO NOTHING
        """
        update_job_sql = """
            UPDATE jobs
            SET status = $2, error_message = NULL, updated_at = NOW()
            WHERE id = $1
        """
        async with self._pool.acquire() as conn:
            async with conn.transaction():
                await conn.execute(insert_result_sql, job_id, output_json, model_used)
                await conn.execute(update_job_sql, job_id, JobStatus.COMPLETED.value)

    async def fail_job(self, job_id: UUID, *, error_message: str) -> None:
        sql = """
            UPDATE jobs
            SET status = $2, error_message = $3, updated_at = NOW()
            WHERE id = $1
        """
        async with self._pool.acquire() as conn:
            await conn.execute(sql, job_id, JobStatus.FAILED.value, error_message)

    async def delete_job(self, job_id: UUID) -> None:
        sql = "DELETE FROM jobs WHERE id = $1"
        async with self._pool.acquire() as conn:
            await conn.execute(sql, job_id)
