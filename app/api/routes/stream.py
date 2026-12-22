import asyncio
import json
import logging
import time
from collections.abc import AsyncIterator

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/stream", tags=["stream"])


class StreamRequest(BaseModel):
    """Input payload for real-time SSE token streaming."""

    document_text: str = Field(..., min_length=1, max_length=20_000)
    task_type: str = Field(default="summarize", pattern="^(summarize|extract|classify)$")
    chunk_delay_ms: int = Field(default=30, ge=0, le=2_000)


def _format_sse(event: str, data: dict[str, object]) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def _build_mock_tokens(payload: StreamRequest) -> list[str]:
    """Week 2 mock token stream (replaced by real LLM provider stream in Week 3)."""
    words = payload.document_text.split()
    preview_words = words[:40]
    header = [f"[{payload.task_type}]"]
    return header + preview_words


async def _acquire_stream_slot(semaphore: asyncio.Semaphore) -> None:
    """Fail fast with 503 if concurrent stream capacity is saturated."""
    try:
        await asyncio.wait_for(semaphore.acquire(), timeout=0.05)
    except TimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Too many concurrent streams. Please retry shortly.",
        ) from exc


@router.post("")
async def stream_document(
    payload: StreamRequest,
    request: Request,
) -> StreamingResponse:
    """Stream processing tokens via Server-Sent Events with TTFT & disconnect cancel."""
    semaphore: asyncio.Semaphore | None = getattr(request.app.state, "stream_semaphore", None)
    if semaphore is None:
        semaphore = asyncio.Semaphore(settings.max_concurrent_streams)
        request.app.state.stream_semaphore = semaphore

    await _acquire_stream_slot(semaphore)
    tokens = _build_mock_tokens(payload)
    started_at = time.perf_counter()

    async def event_generator() -> AsyncIterator[str]:
        sent_tokens = 0
        ttft_ms: float | None = None
        cancelled = False

        try:
            for idx, token in enumerate(tokens):
                if await request.is_disconnected():
                    cancelled = True
                    logger.info(
                        "stream_aborted_client_disconnected",
                        extra={"extra_fields": {"sent_tokens": sent_tokens}},
                    )
                    break

                if payload.chunk_delay_ms > 0:
                    await asyncio.sleep(payload.chunk_delay_ms / 1000.0)

                if ttft_ms is None:
                    ttft_ms = round((time.perf_counter() - started_at) * 1000, 2)
                    yield _format_sse(
                        "meta",
                        {"task_type": payload.task_type, "ttft_ms": ttft_ms},
                    )

                sent_tokens += 1
                yield _format_sse("token", {"index": idx, "text": token})

            if not cancelled:
                total_ms = round((time.perf_counter() - started_at) * 1000, 2)
                yield _format_sse(
                    "done",
                    {
                        "tokens_sent": sent_tokens,
                        "ttft_ms": ttft_ms or 0.0,
                        "total_ms": total_ms,
                    },
                )
        except asyncio.CancelledError:
            logger.info(
                "stream_cancelled_by_server_or_client",
                extra={"extra_fields": {"sent_tokens": sent_tokens}},
            )
            raise
        finally:
            semaphore.release()

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
