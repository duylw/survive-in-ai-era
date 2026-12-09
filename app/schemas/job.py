from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class JobStatus(StrEnum):
    """Lifecycle states for an async document-processing job."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobCreate(BaseModel):
    """Incoming request payload to create an async processing job."""

    document_text: str = Field(..., min_length=1, max_length=50_000)
    task_type: str = Field(default="summarize", pattern="^(summarize|extract|classify)$")
    metadata: dict[str, Any] = Field(default_factory=dict)


class JobRecord(BaseModel):
    """Internal domain representation of a job and its optional result."""

    id: UUID
    idempotency_key: str
    request_hash: str
    payload: dict[str, Any]
    status: JobStatus
    attempts: int = 0
    error_message: str | None = None
    result: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime


class JobAccepted(BaseModel):
    """Immediate 202 response returned to the client after enqueueing."""

    job_id: UUID
    status: JobStatus


class JobDetail(BaseModel):
    """Detailed job status and output returned by GET /jobs/{job_id}."""

    job_id: UUID
    status: JobStatus
    attempts: int
    error_message: str | None = None
    result: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime
