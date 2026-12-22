# 003 — Automated Integration Tests (Real PostgreSQL & Redis)

## 1. Why Unit Tests Alone Are Not Enough

- **Unit tests (`tests/unit/`)** run in `< 1s` using in-memory fakes (`InMemoryJobRepository`, `FakeJobQueue`, `InMemoryRateLimiter`).
  - Great for verifying business logic and HTTP contracts on every commit.
  - **Blind spot:** They cannot prove that real PostgreSQL SQL syntax (`ON CONFLICT DO NOTHING`) or real Redis Lua scripts behave atomically under true concurrency.
- **Integration tests (`tests/integration/`)** talk to real PostgreSQL and Redis containers to verify the hard concurrency and persistence guarantees.

---

## 2. Test Pyramid in This Repo

```mermaid
flowchart TB
    E2E["Manual E2E & Load Tests - Yaak + k6"]
    INT["Integration Tests - tests/integration/ - Real Postgres & Redis"]
    UNIT["Unit Tests - tests/unit/ - In-Memory Fakes, < 1s"]
    UNIT --> INT --> E2E
```

---

## 3. Scenarios Covered

| Test File | Real Dependency | What It Proves |
| :--- | :--- | :--- |
| `test_postgres_idempotency_race.py` | PostgreSQL (`asyncpg`) | Fires **15 concurrent inserts** via `asyncio.gather` with the same `Idempotency-Key` and proves **exactly 1 winner** and **14 replays** pointing to the same `job_id`. |
| `test_postgres_idempotency_race.py` | PostgreSQL (`asyncpg`) | Fires **2 concurrent `complete_job` transactions** for the same job and proves `ON CONFLICT (job_id) DO NOTHING` succeeds without duplicating rows or crashing. |
| `test_redis_rate_limit_and_dlq.py` | Redis (`redis.asyncio`) | Fires **12 simultaneous rate-limit checks** against `limit = 5` and proves the Lua script atomically allows **exactly 5** and blocks **7** with `retry_after_seconds >= 1`. |
| `test_redis_rate_limit_and_dlq.py` | PostgreSQL + Redis | Runs `process_job` on its final attempt (`job_try = 3`) and proves it writes `status = 'failed'` to Postgres and pushes a valid JSON entry to Redis list `dlq:jobs`. |

---

## 4. How Safe Cleanup & Skipping Work

- **Safe skipping when Docker is off:**
  - Running `uv run pytest` without Docker running automatically skips `tests/integration/` instead of failing your local workflow.
- **Strict mode for real verification:**
  - Setting `RUN_INTEGRATION_TESTS=1` turns connection errors into hard failures so integration tests never silently skip when you expect them to run.
- **Zero database pollution:**
  - Every test generates unique UUID-prefixed keys and deletes only its own rows and DLQ entries in `finally` blocks.

---

## 5. How to Run Locally

1. Start PostgreSQL and Redis via Docker Compose:
   ```bash
   docker compose up -d postgres redis
   ```
2. Run integration tests in strict mode:
   ```bash
   RUN_INTEGRATION_TESTS=1 uv run pytest tests/integration -v
   ```
3. Run fast unit tests only (no Docker needed):
   ```bash
   uv run pytest tests/unit -v
   ```
