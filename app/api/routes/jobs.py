from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status

from app.api.dependencies import get_job_service
from app.schemas.job import JobAccepted, JobCreate, JobDetail
from app.services.job_service import JobService
from app.services.protocols import (
    IdempotencyConflictError,
    JobNotFoundError,
    QueueUnavailableError,
)

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", response_model=JobAccepted, status_code=status.HTTP_202_ACCEPTED)
async def create_job(
    payload: JobCreate,
    response: Response,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=128)],
    service: Annotated[JobService, Depends(get_job_service)],
) -> JobAccepted:
    """Enqueue an async document-processing job idempotently."""
    try:
        record, replayed = await service.submit_job(payload, idempotency_key=idempotency_key)
    except IdempotencyConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except QueueUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    if replayed:
        response.headers["X-Idempotent-Replay"] = "true"

    return JobAccepted(job_id=record.id, status=record.status)


@router.get("/{job_id}", response_model=JobDetail, status_code=status.HTTP_200_OK)
async def get_job(
    job_id: UUID,
    service: Annotated[JobService, Depends(get_job_service)],
) -> JobDetail:
    """Fetch current job status and result if completed."""
    try:
        record = await service.get_job(job_id)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return JobDetail(
        job_id=record.id,
        status=record.status,
        attempts=record.attempts,
        error_message=record.error_message,
        result=record.result,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )
