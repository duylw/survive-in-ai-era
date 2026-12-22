# Benchmark 001 — Week 2 Local `k6` Load Test

- **Date:** 2026-12-22
- **Script:** `scripts/load_test/jobs_load.js`
- **Target:** `POST http://127.0.0.1:8000/jobs` (Docker Compose local stack on WSL2)
- **Workload:** 4 stages (`0 → 25 → 60 → 100 → 0` VUs over `70s`, `sleep(0.2)`, `simulate_delay_seconds=0.05`)
- **Rate Limit Config:** `60` requests / `60s` per `X-Client-ID` (Redis Lua atomic fixed window)

---

## Results Summary

| Metric | Value | Threshold / Expectation | Status |
| :--- | :--- | :--- | :--- |
| Total Requests (`http_reqs`) | `15,044` (`195.56 req/s`) | — | — |
| Total Duration | `1m 16.9s` | ~`70s` + ramp-down | PASS |
| Checks (`202` or `429` + `X-Request-ID`) | `100.00%` (`30,088 / 30,088`) | `100%` | PASS |
| Rate-Limited (`429`) | `9,281` (`~61.7%`, `120.65/s`) | > `0` under burst | PASS |
| Accepted (`202`) | `5,763` (`~38.3%`) | — | PASS |
| Unexpected Failures (`http_req_failed`) | `0.00%` (`0 / 15,044`) | `< 5%` | PASS |
| Latency `med` / `avg` | `2.55ms` / `10.03ms` | — | — |
| Latency `p(90)` / `p(95)` | `12.99ms` / `25.79ms` | `p(95) < 500ms` | PASS |
| Latency `max` (`http_req_waiting`) | `2.31s` | Watch tail spike | NOTE |

---

## Key Observations

1. **Rate limiter protected PostgreSQL & ARQ under burst:** About `61.7%` of requests returned `429` directly from Redis Lua without hitting Postgres, keeping `med` latency at `2.55ms` and `0.00%` unexpected errors.
2. **Correlation IDs held on every response:** All `15,044` responses (including all `9,281` `429` responses) carried `X-Request-ID`, confirming `RequestIdMiddleware` sits outside `RateLimitMiddleware`.
3. **Tail latency spike (`max = 2.31s`):** At peak (`99` VUs), at least one request waited `2.31s` — likely queuing behind the bounded `asyncpg` pool (`max_size = 10`) or a transient WSL2 disk flush.
4. **Follow-up comparison:** Re-run with `RATE_LIMIT_ENABLED=false` later to measure the unthrottled Postgres + ARQ saturation point.
