# 002 — Week 2: AI Endpoint Hardening, SSE Streaming & Load Testing

## 1. What (Goal & Scope)

- **Problem:** Week 1 handles async background jobs, but real AI APIs need three more production safeguards right at the HTTP boundary:
  - Users wait too long for a full response unless tokens stream back in real time.
  - Plain text logs from concurrent requests mix together and cannot be traced to a single request or job.
  - One buggy client loop or traffic spike can drain LLM API credits without rate limits and concurrency caps.
- **Goal:** Harden the FastAPI service with **SSE Streaming**, **Structured JSON Logging**, **Redis Rate Limiting**, **concurrency caps**, and a local **`k6` load test**.
- **In Scope (W2):**
  - `POST /stream` using **SSE** (Server-Sent Events) to stream tokens incrementally.
    - Tracks **TTFT** (Time to First Token) on the first chunk.
    - Aborts generation immediately if the client closes the connection.
    - Caps simultaneous active streams with `asyncio.Semaphore`.
  - **Structured JSON Logging** via Python `contextvars`:
    - Automatically injects `request_id` in the API and `job_id` in the ARQ Worker onto every JSON log line.
  - **Redis Rate Limiting**:
    - Uses an atomic **Lua script** inside Redis to enforce per-client request quotas and return `429 Too Many Requests` with `Retry-After`.
  - Local `k6` load test script simulating 25 → 100 concurrent users.
- **Out of Scope (Later Weeks):**
  - Real OpenAI/Gemini streaming adapters and Langfuse spans (W3).
  - Automated Eval Harness and Eval Gate (W4).

---

## 2. Solution & Flow

### HTTP Middleware & Request Pipeline

```mermaid
flowchart LR
    C["Client"] --> REQ["RequestIdMiddleware - Inject X-Request-ID"]
    REQ --> RL["RateLimitMiddleware - Atomic Redis Lua Check"]
    RL -->|"Over limit"| R429["429 Too Many Requests + Retry-After"]
    RL -->|"Allowed"| ROUTE["FastAPI Routes - /jobs or /stream"]
    ROUTE -->|"POST /stream"| SEM["asyncio.Semaphore - Max Concurrent Streams"]
    SEM -->|"Full"| R503["503 Service Unavailable"]
    SEM -->|"Slot acquired"| SSE["SSE Generator - meta -> token -> done"]
```

### SSE Disconnect Cancellation Flow

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant API as POST /stream
    participant SEM as Semaphore

    C->>API: POST /stream
    API->>SEM: acquire slot (timeout 50ms)
    API-->>C: event: meta { ttft_ms }
    loop Each token
        API->>API: Check request.is_disconnected()
        alt Client still connected
            API-->>C: event: token { index, text }
        else Client closed tab
            API->>API: Break loop & stop generating
        end
    end
    API->>SEM: release slot (in finally)
```

---

## 3. Contracts, Edge Cases & Trade-offs

### Key Contracts
- **Headers on every response:**
  - `X-Request-ID`: echoed from the client header or generated as a UUID4.
  - `X-RateLimit-Limit` and `X-RateLimit-Remaining`: returned on non-health endpoints when rate limiting is enabled.
  - `Retry-After`: seconds until the window resets, returned on `429`.
- **Endpoint `POST /stream`:**
  - Content-Type: `text/event-stream` with `Cache-Control: no-cache` and `X-Accel-Buffering: no`.
  - `X-Accel-Buffering: no` disables reverse-proxy buffering in Nginx/Cloud proxies so chunks reach the browser immediately.
  - Emits three event types:
    - `meta`: task metadata plus `ttft_ms`.
    - `token`: sequential token chunks.
    - `done`: final summary with `tokens_sent`, `ttft_ms`, and `total_ms`.

### Edge Cases (When Things Go Wrong)

- **Middleware ordering bug:**
  - *Risk:* If `RateLimitMiddleware` runs outside `RequestIdMiddleware`, then `429` responses would miss `X-Request-ID` in logs and headers.
  - *Fix:* Add `RequestIdMiddleware` last in `app/main.py` so Starlette runs it outermost.
- **Race condition in Redis rate-limit counter:**
  - *Risk:* Running `INCR` and `EXPIRE` as two separate network calls can leave a key with no TTL if the process crashes between them, banning a client forever.
  - *Fix:* Execute `INCR` + conditional `EXPIRE` + `TTL` inside a single atomic **Redis Lua script**.
- **Redis hiccup during rate limiting:**
  - *Risk:* Blocking all traffic when the limiter fails turns a minor Redis glitch into a full API outage.
  - *Fix:* **Fail-open** policy — log `rate_limiter_unavailable_fail_open` and let requests proceed until Redis recovers.
  - *Trade-off:* Protects availability over strict quota enforcement during brief Redis outages.
- **Client disconnects mid-stream:**
  - *Risk:* Continuing to stream tokens from an LLM after the user closes the tab wastes money and holds a concurrency slot.
  - *Fix:* Check `await request.is_disconnected()` on each chunk, handle `asyncio.CancelledError`, and always release the semaphore inside `finally`.
- **Health probes getting rate-limited:**
  - *Risk:* Load balancers and Kubernetes/Cloud Run probes could receive `429` and mark a healthy container dead.
  - *Fix:* Exempt `/healthz`, `/readyz`, and OpenAPI docs from `RateLimitMiddleware`.

---

## 4. Implementation Map & Verification

- **Core:** `app/core/config.py`, `app/core/logging.py`
- **Middleware:** `app/api/middleware/request_id.py`, `app/api/middleware/rate_limit.py`
- **Routes & Entrypoint:** `app/api/routes/stream.py`, `app/main.py`, `app/workers/{tasks,settings}.py`
- **Tests & Load Scripts:**
  - Unit tests: `tests/unit/test_rate_limit.py`, `tests/unit/test_stream_api.py`, `tests/unit/test_logging.py`
  - Load test: `scripts/load_test/jobs_load.js`
  - Yaak collection: `scripts/api/week2.postman_collection.json`

### How to Verify Locally
1. **Unit tests:** Run `uv run pytest tests/unit -v`.
2. **Test SSE Streaming & Cancel:**
   - Start Docker Compose with `docker compose up --build`.
   - Import `scripts/api/week2.postman_collection.json` into Yaak or run `curl -N`:
     ```bash
     curl -N -X POST http://127.0.0.1:8000/stream \
       -H "Content-Type: application/json" \
       -d '{"document_text": "Hello streaming AI world", "chunk_delay_ms": 100}'
     ```
   - Press `Ctrl+C` halfway through a slow stream and check `docker compose logs api` for `stream_aborted_client_disconnected` or `stream_cancelled_by_server_or_client` in JSON format.
3. **Test Load & Rate Limiting (`k6`):**
   ```bash
   k6 run scripts/load_test/jobs_load.js
   ```
   - Observe `p(95)` latency and `http_429_rate_limited` counter in the `k6` summary.
