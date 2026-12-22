import asyncio
import json

import httpx

from app.main import create_app


def _parse_sse_events(raw_text: str) -> list[tuple[str, dict[str, object]]]:
    events: list[tuple[str, dict[str, object]]] = []
    for block in raw_text.strip().split("\n\n"):
        if not block.strip():
            continue
        event_name = ""
        data_line = ""
        for line in block.splitlines():
            if line.startswith("event: "):
                event_name = line.removeprefix("event: ").strip()
            elif line.startswith("data: "):
                data_line = line.removeprefix("data: ").strip()
        if event_name and data_line:
            events.append((event_name, json.loads(data_line)))
    return events


async def test_stream_endpoint_emits_meta_tokens_and_done() -> None:
    app = create_app()
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/stream",
            json={
                "document_text": "FastAPI streaming tokens cleanly",
                "task_type": "summarize",
                "chunk_delay_ms": 0,
            },
            headers={"X-Request-ID": "req-stream-1"},
        )

    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/event-stream")
    assert resp.headers["X-Request-ID"] == "req-stream-1"

    events = _parse_sse_events(resp.text)
    event_names = [name for name, _ in events]
    assert event_names[0] == "meta"
    assert event_names[-1] == "done"
    assert "ttft_ms" in events[0][1]
    # Header token "[summarize]" + 4 words = 5 tokens.
    assert events[-1][1]["tokens_sent"] == 5


async def test_stream_endpoint_returns_503_when_concurrency_saturated() -> None:
    app = create_app()
    # Pre-exhaust semaphore to simulate all stream slots occupied.
    sem = asyncio.Semaphore(1)
    await sem.acquire()
    app.state.stream_semaphore = sem

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/stream",
            json={"document_text": "Blocked when full", "chunk_delay_ms": 0},
        )

    sem.release()
    assert resp.status_code == 503
