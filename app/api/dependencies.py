from typing import Annotated

from fastapi import Depends, Request

from app.repositories.job_repository import PostgresJobRepository
from app.services.job_service import JobService
from app.services.protocols import JobQueue, JobRepository
from app.workers.queue import ArqJobQueue


def get_job_repository(request: Request) -> JobRepository:
    """Provide the configured JobRepository from app state."""
    return PostgresJobRepository(request.app.state.db_pool)


def get_job_queue(request: Request) -> JobQueue:
    """Provide the configured JobQueue from app state."""
    return ArqJobQueue(request.app.state.arq_pool)


def get_job_service(
    repo: Annotated[JobRepository, Depends(get_job_repository)],
    queue: Annotated[JobQueue, Depends(get_job_queue)],
) -> JobService:
    """Wire JobService via FastAPI Dependency Injection (DIP)."""
    return JobService(repo=repo, queue=queue)
