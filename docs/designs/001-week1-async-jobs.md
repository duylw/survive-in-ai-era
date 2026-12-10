# 001 — Week 1: Async Document Processing Service

## 1. What (Goal & Scope)

- **Problem:** Document and AI processing is slow — often taking several seconds per request. If the HTTP API waits for it to finish, client requests time out and server connections fill up.
- **Goal:** Accept requests and respond immediately with `202 Accepted` and a `job_id`, while background workers process the job safely.
- **In Scope (Week 1):**
  - `POST /jobs` — submit a job safely with duplicate protection.
  - `GET /jobs/{job_id}` — check current job status and final output.
  - `/healthz` and `/readyz`:
    - `/healthz` checks whether the process is alive.
    - `/readyz` checks whether the API can reach PostgreSQL and Redis.
  - Background worker with **ARQ**:
    - ARQ is a lightweight async Redis job queue for Python.
    - Supports retry with exponential backoff (`2s → 4s`) and a **DLQ** (Dead Letter Queue).
    - A DLQ is a side list where permanently failed jobs are saved so they can be inspected later instead of disappearing.
  - **Graceful shutdown**:
    - Triggered when Docker or the OS sends `SIGTERM` (the polite stop signal).
    - Finishes active jobs and closes DB/Redis connections cleanly before the process exits.
- **Out of Scope (Later Weeks):**
  - Rate limiting and PostgreSQL index tuning (W2).
  - Real LLM Gateway, Guardrails, and Tracing (W3).
  - Hardened multi-stage Dockerfile and CI/CD (W4).

---

## 2. Solution & Flow

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant API as FastAPI (app/api)
    participant SVC as JobService (app/services)
    participant DB as PostgreSQL
    participant Q as Redis / ARQ
    participant W as ARQ Worker

    C->>API: POST /jobs (Header: Idempotency-Key)
    API->>SVC: submit_job(payload, key)
    SVC->>DB: INSERT job ON CONFLICT DO NOTHING
    alt New job
        SVC->>Q: enqueue process_job(job_id)
        API-->>C: 202 Accepted { job_id, status: "pending" }
    else Duplicate key + same payload
        API-->>C: 202 Accepted (X-Idempotent-Replay: true)
    else Duplicate key + different payload
        API-->>C: 409 Conflict
    end

    Q->>W: Pop job_id
    W->>DB: Check job status
    alt Already completed
        W-->>W: Skip (safe duplicate guard)
    else Needs processing
        W->>DB: Mark status = "processing"
        W->>W: Run async document task
        alt Success
            W->>DB: Save result + mark "completed" (1 transaction)
        else Temporary failure (try < 3)
            W->>Q: Schedule retry after 2^try seconds
        else Final failure (try >= 3)
            W->>DB: Mark status = "failed" + error_message
            W->>Q: Push failure record to Redis list "dlq:jobs"
        end
    end
```

### Who Owns What (4-Layer Rule)

```mermaid
flowchart LR
    API["app/api/ - HTTP & Validation"] --> SVC["app/services/ - Business Logic"]
    SVC --> PROTO["app/services/protocols.py - Interfaces"]
    W["app/workers/tasks.py - Background Tasks"] --> PROTO
    REPO["app/repositories/ - PostgreSQL Queries"] -.->|implements| PROTO
    Q["app/workers/queue.py - ARQ / Redis Queue"] -.->|implements| PROTO
```

- `app/api/`: Handles HTTP headers, status codes, and Pydantic input validation only.
- `app/services/`: Core logic for idempotency checks and enqueue orchestration.
  - Depends only on `Protocol` interfaces, so unit tests run in milliseconds without real PostgreSQL or Redis.
- `app/repositories/`: All PostgreSQL SQL queries via `asyncpg`.
- `app/workers/`: Executes heavy tasks in the background and manages retries and DLQ storage.

---

## 3. Contracts, Edge Cases & Trade-offs

### Key Contracts
- **API:**
  - `POST /jobs` — returns `202 Accepted` with `{ job_id, status }`.
    - Requires the `Idempotency-Key` header: a unique ID created by the client so retrying the same HTTP call does not create duplicate jobs.
  - `GET /jobs/{job_id}` — returns status (`pending`, `processing`, `completed`, `failed`), attempt count, error message, and result.
    - Returns `404 Not Found` if the job does not exist.
- **Database (`001_init_jobs.sql`):**
  - `jobs`: stores `id`, `idempotency_key` (unique), `request_hash`, `payload`, `status`, `attempts`, `error_message`, and timestamps.
    - `request_hash` is a SHA-256 fingerprint of the request body used to detect mismatched replays.
  - `results`: stores `job_id` (unique foreign key to `jobs.id`), `output`, and `model_used`.

### Edge Cases (When Things Go Wrong)

- **Two identical requests hit at the exact same millisecond:**
  - *Risk:* A normal "check then insert" flow has a race condition that can create two jobs.
  - *Fix:* Use an **atomic DB write** — a single indivisible database step (`UNIQUE(idempotency_key)` + `INSERT ... ON CONFLICT DO NOTHING`) so PostgreSQL picks one winner safely.
- **Client reuses an old `Idempotency-Key` with different data:**
  - *Risk:* Silently returning the old job would hide a client bug.
  - *Fix:* Compare `request_hash` of the sorted JSON payload; if it does not match, return `409 Conflict`.
- **Redis fails right after PostgreSQL inserts the job:**
  - *Risk:* The key stays stuck in `pending` forever and blocks future retries.
  - *Fix:* `JobService` deletes the newly created row before returning `503 Service Unavailable`.
- **Worker crashes after processing, causing a duplicate run:**
  - *Risk:* Queues provide **at-least-once delivery**, meaning the same job may be delivered more than once and cause duplicate rows or double LLM billing.
  - *Fix:* The worker skips execution if `status == "completed"` and saves results using `ON CONFLICT (job_id) DO NOTHING`.
- **Job fails permanently (poison pill):**
  - *Risk:* ARQ has no built-in DLQ; failed job results expire from Redis after 1 hour.
  - *Fix:* After `max_tries = 3`, mark `jobs.status = "failed"` in PostgreSQL and push the failure record into Redis list `dlq:jobs`.
- **Container stops mid-job (`SIGTERM`):**
  - *Risk:* Abrupt exit leaks DB connections or drops active jobs.
  - *Fix:*
    - FastAPI `lifespan` closes DB and Redis pools cleanly.
    - ARQ waits up to `10s` (`job_completion_wait`) inside Docker's `15s` grace period, re-queues unfinished jobs (`retry_jobs = True`), and closes its DB pool on shutdown.

### Main Trade-off
- **Eventual consistency:**
  - Instead of receiving the final answer in one HTTP call, the client gets `202 Accepted` immediately and must poll `GET /jobs/{id}` for the result.
  - We accept this trade-off to keep API responses fast (`< 50ms`) and absorb traffic spikes without timeouts.

---

## 4. Implementation Map & Verification

- **Core & Schemas:** `app/core/{config,database,redis}.py`, `app/schemas/job.py`
- **4 Layers:** `app/api/`, `app/services/{protocols,job_service}.py`, `app/repositories/{job_repository.py,migrations/001_init_jobs.sql}`, `app/workers/{queue,tasks,settings}.py`, `app/main.py`
- **Infra & Tests:** `Dockerfile`, `docker-compose.yml`, `tests/conftest.py`, `tests/unit/test_{job_service,jobs_api,worker_task}.py`

### How to Verify Locally
1. **Unit tests (no Docker needed):** Run `uv run pytest -v` to execute all 12 in-memory tests.
2. **Start local stack:** Run `docker compose up --build`.
3. **Manual checks:**
   - **Readiness:** `curl http://localhost:8000/readyz`
   - **Idempotent replay:** Send `POST /jobs` twice with the same `Idempotency-Key` → the second response returns the same `job_id` and header `X-Idempotent-Replay: true`.
   - **Payload conflict:** Reuse the same `Idempotency-Key` with a different `document_text` → expect `409 Conflict`.
   - **Retry & DLQ:** Send `"metadata": {"simulate_error": true}` → watch retries in worker logs, then run `docker compose exec redis redis-cli LRANGE dlq:jobs 0 -1`.
   - **Graceful shutdown:** Send `"metadata": {"simulate_delay_seconds": 5}` and run `docker compose stop worker` → confirm clean DB pool shutdown in logs.
