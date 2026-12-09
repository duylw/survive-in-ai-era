from uuid import uuid4

import httpx
import pytest

from app.api.dependencies import get_job_service
from app.main import create_app
from app.services.job_service import JobService
from tests.conftest import FakeJobQueue, InMemoryJobRepository


@pytest.fixture
async def api_client(
    job_repo: InMemoryJobRepository,
    job_queue: FakeJobQueue,
) -> httpx.AsyncClient:
    app = create_app()
    app.dependency_overrides[get_job_service] = lambda: JobService(
        repo=job_repo,
        queue=job_queue,
    )
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


async def test_healthz(api_client: httpx.AsyncClient) -> None:
    resp = await api_client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


async def test_create_and_replay_job_endpoint(api_client: httpx.AsyncClient) -> None:
    headers = {"Idempotency-Key": "req-123"}
    body = {"document_text": "Analyze this invoice", "task_type": "extract"}

    first = await api_client.post("/jobs", json=body, headers=headers)
    assert first.status_code == 202
    assert "X-Idempotent-Replay" not in first.headers
    job_id = first.json()["job_id"]

    replay = await api_client.post("/jobs", json=body, headers=headers)
    assert replay.status_code == 202
    assert replay.headers.get("X-Idempotent-Replay") == "true"
    assert replay.json()["job_id"] == job_id

    detail = await api_client.get(f"/jobs/{job_id}")
    assert detail.status_code == 200
    assert detail.json()["status"] == "pending"


async def test_create_job_conflict_returns_409(api_client: httpx.AsyncClient) -> None:
    headers = {"Idempotency-Key": "req-conflict"}
    await api_client.post("/jobs", json={"document_text": "First"}, headers=headers)

    conflict = await api_client.post("/jobs", json={"document_text": "Second"}, headers=headers)
    assert conflict.status_code == 409


async def test_create_job_missing_idempotency_key_returns_422(
    api_client: httpx.AsyncClient,
) -> None:
    resp = await api_client.post("/jobs", json={"document_text": "No header"})
    assert resp.status_code == 422


async def test_get_unknown_job_returns_404(api_client: httpx.AsyncClient) -> None:
    resp = await api_client.get(f"/jobs/{uuid4()}")
    assert resp.status_code == 404
