import json
import logging

import httpx
import pytest

from app.core.logging import JsonLogFormatter, job_id_var, request_id_var
from app.main import create_app


def test_json_log_formatter_includes_request_and_job_context() -> None:
    formatter = JsonLogFormatter()
    req_token = request_id_var.set("req-abc-123")
    job_token = job_id_var.set("job-xyz-789")
    try:
        record = logging.LogRecord(
            name="app.test",
            level=logging.INFO,
            pathname=__file__,
            lineno=10,
            msg="processing_started",
            args=(),
            exc_info=None,
        )
        record.extra_fields = {"ttft_ms": 42.5}
        output = formatter.format(record)
    finally:
        request_id_var.reset(req_token)
        job_id_var.reset(job_token)

    parsed = json.loads(output)
    assert parsed["level"] == "INFO"
    assert parsed["message"] == "processing_started"
    assert parsed["request_id"] == "req-abc-123"
    assert parsed["job_id"] == "job-xyz-789"
    assert parsed["ttft_ms"] == 42.5


async def test_request_id_middleware_logs_status_code_and_preserves_header(
    caplog: pytest.LogCaptureFixture,
) -> None:
    app = create_app()
    transport = httpx.ASGITransport(app=app)

    with caplog.at_level(logging.INFO, logger="app.api.middleware.request_id"):
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/healthz", headers={"X-Request-ID": "req-health-1"})

    assert resp.status_code == 200
    assert resp.headers["X-Request-ID"] == "req-health-1"

    access_records = [r for r in caplog.records if r.getMessage() == "http_request_completed"]
    assert len(access_records) == 1
    extra = access_records[0].extra_fields  # type: ignore[attr-defined]
    assert extra["status_code"] == 200
    assert extra["path"] == "/healthz"
    assert extra["method"] == "GET"
