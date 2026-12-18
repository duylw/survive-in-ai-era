# 6-Week Study Guide & Curated Resources

> Companion guide to [RoadMap_FastTrack.md](./RoadMap_FastTrack.md).
> For each week, this answers two concrete questions: **what exact concepts to master** and **where to learn them** in focused weekday study slots (1.5–2h/evening).

---

## How to Use This Guide (No-Note Fast Loop)

1. **Skim (15–20 min/topic):** Read **only** the listed links for the current week to grasp the core idea and failure modes — no manual note-taking or long courses.
2. **3-Question Reality Check (2 min):** Tell the AI you finished skimming and answer **3 short production-scenario questions** to confirm your mental model.
3. **Top-Down Design → Build & Break:** Approve the numbered Design Brief (`docs/designs/`), then review the code, run it locally, and break-test it.
4. **Repo as Living Notes:** Track progress with checkboxes in [RoadMap_FastTrack.md](./RoadMap_FastTrack.md) — your Design Briefs, benchmarks, postmortems, and ADRs serve as your interview-ready notes.

---

## Week 1: Python Async, FastAPI Reliability, Idempotency & Queues *(Completed)*

### What Specifically to Learn
- **Python `asyncio` & FastAPI concurrency:** Event Loop vs GIL; why blocking sync I/O (`requests`, `time.sleep`) inside `async def` freezes all requests; `async def` vs `def` routes.
- **Graceful Shutdown (`SIGTERM`):** FastAPI `lifespan` and ARQ `job_completion_wait` vs container `SIGKILL` grace periods.
- **Idempotency Pattern:** `Idempotency-Key` header, atomic DB write (`ON CONFLICT DO NOTHING`), and SHA-256 payload conflict detection (`409`).
- **Async Task Queues (`ARQ`):** Producer vs Worker separation, Exponential Backoff retry, and manual DLQ persistence in Postgres + Redis.

### Where to Learn
- FastAPI Docs — [Concurrency and async / await](https://fastapi.tiangolo.com/async/) & [Lifespan Events](https://fastapi.tiangolo.com/advanced/events/)
- Stripe Engineering Blog — [Designing robust and predictable APIs with idempotency](https://stripe.com/blog/idempotency)
- ARQ Documentation — [ARQ Official Docs](https://arq-docs.helpmanual.io/)
- 12-Factor App — [Factor IX: Disposability](https://12factor.net/disposability)

---

## Week 2: AI Endpoint Hardening, SSE Streaming, Logging & Load Testing

### What Specifically to Learn
- **SSE Streaming (`StreamingResponse`):**
  - How Server-Sent Events (`text/event-stream`) stream tokens incrementally from FastAPI.
  - Measuring **TTFT** (Time to First Token) vs total stream time.
  - Handling **client disconnects** (`await request.is_disconnected()` / generator `asyncio.CancelledError`) so the server stops calling the LLM instead of burning tokens for a closed tab.
- **Structured JSON Logging & Concurrency Control:**
  - Logging valid JSON with `contextvars` so `request_id` and `job_id` appear automatically on every log line across async tasks.
  - Explicit `httpx.Timeout` (connect/read/write), `asyncio.Semaphore` to cap concurrent LLM calls, and basic `asyncpg` pool sizing.
- **Redis Rate Limiting:**
  - Token Bucket vs Sliding Window algorithms.
  - Why check-and-increment must be **atomic** (Redis Lua script / pipeline) and returning proper `429 Too Many Requests` + `Retry-After` headers.
- **Local Load Testing (`k6`):**
  - Virtual Users (VUs), ramp-up stages, reading `p95`/`p99` latency vs error rate, and verifying rate limiting under burst load.

### Where to Learn
- MDN Web Docs — [Using Server-Sent Events (SSE)](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events) *(~15 min)*
- FastAPI Docs — [StreamingResponse](https://fastapi.tiangolo.com/advanced/custom-response/#streamingresponse) & [Middleware](https://fastapi.tiangolo.com/tutorial/middleware/)
- `structlog` Docs — [Why structlog & Context Variables](https://www.structlog.org/en/stable/contextvars.html) *(great mental model for async JSON logging)*
- Redis Docs — [Rate Limiting Overview](https://redis.io/glossary/rate-limiting/)
- Grafana k6 Docs — [Get Started & Test Lifecycle](https://grafana.com/docs/k6/latest/)

---

## Week 3: LLM Gateway, FinOps, Guardrails, Resilience & AI Tracing

### What Specifically to Learn
- **Resilience Patterns:** Circuit Breaker state machine (`Closed → Open → Half-Open`), Exponential Backoff with **Full Jitter** (avoiding Thundering Herd on `429`), and Fallback across providers.
- **AI FinOps & Routing:** Exact vs Semantic Caching (Redis), Hybrid deterministic rules before calling an LLM, Tiered Model Routing (cheap model vs frontier model), and hard Token Budget limits.
- **Security Guardrails:** Input length caps, PII redaction (emails, phones, API keys), basic Prompt Injection defenses, and strict JSON output validation via Pydantic.
- **AI Tracing (Langfuse + OpenTelemetry):** Trace vs Span hierarchy, tracking TTFT, total latency, retries, token usage, and USD cost per `job_id`.

### Where to Learn
- AWS Architecture Blog — [Exponential Backoff And Jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/)
- Martin Fowler — [Circuit Breaker](https://martinfowler.com/bliki/CircuitBreaker.html)
- Anthropic Engineering — [Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents)
- OWASP — [Top 10 for LLM Applications](https://genai.owasp.org/llm-top-10/) *(focus on LLM01: Prompt Injection & LLM02: Sensitive Info Disclosure)*
- Langfuse Docs — [Tracing & OpenTelemetry Integration](https://langfuse.com/docs/tracing)

---

## Week 4: Eval-Driven CI/CD (Golden Datasets & Eval Gate)

### What Specifically to Learn
- **LLM Evaluations:**
  - Designing a Golden Dataset (happy path, edge cases, dirty/adversarial inputs).
  - Deterministic scorers (exact match, JSON schema) vs LLM-as-a-Judge (binary pass/fail rubrics to reduce judge variance).
  - Measuring Accuracy, `p50`/`p95` Latency, and Cost per 1,000 requests.
- **GitHub Actions Eval Gate:**
  - Workflow triggers (`pull_request`, `push`), `secrets`, running `ruff` + `pytest` + lightweight eval script.
  - Failing CI automatically (non-zero exit code) if Accuracy drops or Cost exceeds threshold.

### Where to Learn
- Hamel Husain — [Your AI Product Needs Evals](https://hamel.dev/blog/posts/evals/) *(gold-standard practical guide)*
- OpenAI Docs — [Evaluation Best Practices](https://platform.openai.com/docs/guides/evals)
- GitHub Actions Docs — [Understanding GitHub Actions](https://docs.github.com/en/actions/about-github-actions/understanding-github-actions)

---

## Week 5: Hardened Docker, Serverless Containers & Lightweight Terraform

### What Specifically to Learn
- **Production Docker (`uv`):** Multi-stage builds, `.dockerignore`, layer caching order, `--mount=type=cache` / `--no-cache` (avoiding bloated caches inside the image), non-root `USER`, slim images for fast Cold Starts, and `HEALTHCHECK`.
- **Serverless Containers (Cloud Run & ECS Fargate):**
  - Concurrency per instance, min/max instances, cold starts, CPU allocation, request timeouts vs slow LLM calls, `SIGTERM` `10s` grace period, and Cloud Run Jobs for async workers.
- **Lightweight Terraform:** Providers, Resources, Variables, Outputs, safe secrets handling, and the strict lifecycle (`plan` → `apply` → verify → `destroy` with zero billable leftovers).

### Where to Learn
- Astral `uv` Docs — [Using uv in Docker](https://docs.astral.sh/uv/guides/integration/docker/)
- Docker Official Docs — [Building Best Practices](https://docs.docker.com/build/building/best-practices/)
- Google Cloud Docs — [Cloud Run Container Runtime Contract](https://cloud.google.com/run/docs/container-contract) *(must-read for internship)*
- AWS ECS Docs — [AWS Fargate for Amazon ECS](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/AWS_Fargate.html)
- HashiCorp Developer — [Terraform AWS Get Started](https://developer.hashicorp.com/terraform/tutorials/aws-get-started) *(focus on core workflow, skip heavy VPC modules)*

---

## Week 6: AI Chaos Testing, Postmortems & AI System Design (TA Capstone)

### What Specifically to Learn
- **AI Chaos Testing & Debugging:** Hypothesis → inject fault (`429` storm, `30s` LLM timeout, prompt injection, Redis outage) → correlate `request_id` across JSON logs and Langfuse traces to diagnose root cause in `< 3 minutes`.
- **Blameless SRE Postmortems:** Summary, User Impact, Timeline (UTC), Root Cause (5 Whys), and Action Items.
- **LLM Inference Internals (TA-Level):**
  - Prefill (compute-bound, drives **TTFT**) vs Decode (memory-bandwidth-bound, drives **TPOT**).
  - **KV-Cache** memory growth, Continuous Batching (`vLLM`), and break-even math for **Self-Hosted GPU vs Managed API**.
- **ADRs & AI FinOps Unit Economics:** Writing concise Architecture Decision Records and calculating cost per 1M requests (before vs after caching and tiered routing).

### Where to Learn
- Google SRE Book (Free) — [Postmortem Culture: Learning from Failure](https://sre.google/sre-book/postmortem-culture/) & [Example Postmortem](https://sre.google/sre-book/example-postmortem/)
- Anyscale Blog — [How Continuous Batching Enables 23x Throughput in LLM Inference](https://www.anyscale.com/blog/continuous-batching-llm-inference)
- [ADR GitHub Organization](https://adr.github.io/) *(lightweight MADR / Nygard templates)*
