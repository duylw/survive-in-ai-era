import httpx
import pytest

from app.api.dependencies import get_job_service
from app.api.middleware.rate_limit import InMemoryRateLimiter
from app.main import create_app
from app.services.job_service import JobService
from tests.conftest import FakeJobQueue, InMemoryJobRepository


class FailingRateLimiter:
    """Simulates a transient Redis failure to verify fail-open middleware behavior."""

    async def check(self, key: str):
        raise ConnectionError("Redis timeout")


async def test_rate_limit_enforces_limit_and_returns_429(
    job_repo: InMemoryJobRepository,
    job_queue: FakeJobQueue,
) -> None:
    app = create_app()
    app.state.rate_limiter = InMemoryRateLimiter(limit=2, window_seconds=60)
    app.dependency_overrides[get_job_service] = lambda: JobService(repo=job_repo, queue=job_queue)

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r1 = await client.post(
            "/jobs",
            json={"document_text": "One"},
            headers={"Idempotency-Key": "rl-1", "X-Client-ID": "user-a"},
        )
        r2 = await client.post(
            "/jobs",
            json={"document_text": "Two"},
            headers={"Idempotency-Key": "rl-2", "X-Client-ID": "user-a"},
        )
        r3 = await client.post(
            "/jobs",
            json={"document_text": "Three"},
            headers={"Idempotency-Key": "rl-3", "X-Client-ID": "user-a"},
        )
        # Health endpoints remain exempt even when client quota is exhausted.
        health = await client.get("/healthz", headers={"X-Client-ID": "user-a"})

    assert r1.status_code == 202
    assert r1.headers["X-RateLimit-Remaining"] == "1"
    assert r2.status_code == 202
    assert r2.headers["X-RateLimit-Remaining"] == "0"
    assert r3.status_code == 429
    assert int(r3.headers["Retry-After"]) >= 1
    assert "X-Request-ID" in r3.headers
    assert health.status_code == 200


async def test_rate_limit_fails_open_when_backend_errors(
    job_repo: InMemoryJobRepository,
    job_queue: FakeJobQueue,
) -> None:
    app = create_app()
    app.state.rate_limiter = FailingRateLimiter()
    app.dependency_overrides[get_job_service] = lambda: JobService(repo=job_repo, queue=job_queue)

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/jobs",
            json={"document_text": "Fail open works"},
            headers={"Idempotency-Key": "rl-fail-open"},
        )

    assert resp.status_code == 202


@pytest.mark.parametrize("client_a,client_b", [("alice", "bob")])
async def test_rate_limit_isolates_clients(
    client_a: str,
    client_b: str,
    job_repo: InMemoryJobRepository,
    job_queue: FakeJobQueue,
) -> None:
    app = create_app()
    app.state.rate_limiter = InMemoryRateLimiter(limit=1, window_seconds=60)
    app.dependency_overrides[get_job_service] = lambda: JobService(repo=job_repo, queue=job_queue)

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        a1 = await client.post(
            "/jobs",
            json={"document_text": "A1"},
            headers={"Idempotency-Key": "iso-1", "X-Client-ID": client_a},
        )
        a2 = await client.post(
            "/jobs",
            json={"document_text": "A2"},
            headers={"Idempotency-Key": "iso-2", "X-Client-ID": client_a},
        )
        b1 = await client.post(
            "/jobs",
            json={"document_text": "B1"},
            headers={"Idempotency-Key": "iso-3", "X-Client-ID": client_b},
        )

    assert a1.status_code == 202
    assert a2.status_code == 429
    assert b1.status_code == 202
