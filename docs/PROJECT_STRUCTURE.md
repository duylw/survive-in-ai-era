# Target Project Structure (End-of-Roadmap Blueprint)

> This document shows what the repository will look like once all 6 weeks of [RoadMap_FastTrack.md](./RoadMap_FastTrack.md) are completed.
> **Rule:** Do **not** create all folders upfront. Introduce each directory only in the week marked (`[W1]`–`[W6]`) to avoid empty boilerplate.

---

## 1. Full Repository Tree

```text
survive-in-ai-era/
├── .github/
│   └── workflows/
│       └── ci.yml                      # [W4] ruff → Unit tests → Eval Gate
│
├── app/                                # Core Python application package
│   ├── __init__.py                     # [W1]
│   ├── main.py                         # [W1] FastAPI app entrypoint, lifespan (SIGTERM graceful shutdown)
│   ├── core/                           # [W1-W2] Cross-cutting infrastructure & config
│   │   ├── config.py                   # [W1] Pydantic Settings (env vars, pool sizes, timeouts, budgets)
│   │   ├── logging.py                  # [W2] Structured JSON logging + request_id / job_id context
│   │   ├── database.py                 # [W1] asyncpg connection pool setup
│   │   └── redis.py                    # [W1-W2] Redis client & ARQ pool setup
│   │
│   ├── api/                            # [W1-W2] HTTP layer ONLY (SRP: parsing, validation, status codes)
│   │   ├── dependencies.py             # [W1] FastAPI Depends wiring (DIP)
│   │   ├── middleware/
│   │   │   ├── request_id.py           # [W2] Inject X-Request-ID into JSON logs & responses
│   │   │   └── rate_limit.py           # [W2] Redis Token Bucket / Sliding Window rate limiter
│   │   └── routes/
│   │       ├── health.py               # [W1] /healthz (liveness) & /readyz (DB/Redis readiness)
│   │       ├── jobs.py                 # [W1] POST /jobs (Idempotency-Key), GET /jobs/{id}
│   │       └── stream.py               # [W2] POST /stream (SSE streaming, TTFT & disconnect cancel)
│   │
│   ├── schemas/                        # [W1, W3] Pydantic request/response & domain DTOs
│   │   ├── job.py                      # [W1] JobCreate, JobAccepted, JobDetail, JobStatus
│   │   └── llm.py                      # [W3] Normalized LLMRequest, LLMResponse, StructuredOutput
│   │
│   ├── services/                       # [W1, W3] Business logic & orchestration (depends on Protocols)
│   │   ├── protocols.py                # [W1] typing.Protocol interfaces (JobRepository, JobQueue, LLMProvider)
│   │   └── job_service.py              # [W1] Job creation, idempotency check, enqueue orchestration
│   │
│   ├── repositories/                   # [W1] Data access ONLY (Repository Pattern)
│   │   ├── job_repository.py           # [W1] Postgres queries (atomic ON CONFLICT, transaction)
│   │   └── migrations/                 # [W1] SQL schema migrations
│   │
│   ├── workers/                        # [W1] Background queue consumers (ARQ)
│   │   ├── queue.py                    # [W1] ArqJobQueue adapter
│   │   ├── settings.py                 # [W1] ARQ WorkerSettings, job_completion_wait, SIGTERM handling
│   │   └── tasks.py                    # [W1] Async job processing, Exponential Backoff + DLQ
│   │
│   └── gateway/                        # [W3] Production LLM Gateway (AI Platform layer)
│       ├── factory.py                  # [W3] Assemble provider + decorator stack from config
│       ├── router.py                   # [W3] Tiered Model Routing (Strategy Pattern)
│       ├── providers/                  # [W3] Vendor SDK Adapters (Adapter + LSP)
│       │   ├── base.py                 # [W3] Normalized exceptions (RateLimitError, TimeoutError)
│       │   ├── openai_adapter.py       # [W3]
│       │   ├── gemini_adapter.py       # [W3]
│       │   └── mock_adapter.py         # [W3] Deterministic fake for zero-cost tests
│       ├── decorators/                 # [W3] Composable middleware stack (Decorator Pattern)
│       │   ├── tracing.py              # [W3] Langfuse / OpenTelemetry spans (TTFT, tokens, cost)
│       │   ├── cost_tracking.py        # [W3] Token accounting & budget limit enforcement
│       │   ├── cache.py                # [W3] Redis Cache-Aside + hybrid deterministic rules
│       │   └── resilience.py           # [W3] Retry with Jitter + Circuit Breaker + Fallback
│       └── guardrails/                 # [W3] Input/Output safety pipeline (Chain of Responsibility)
│           ├── pipeline.py             # [W3] Chain runner
│           ├── pii_redaction.py        # [W3] Mask emails, phone numbers, API keys
│           ├── prompt_injection.py     # [W3] Basic injection detection
│           └── schema_validator.py     # [W3] Strict Pydantic JSON output enforcement
│
├── evals/                              # [W4] Automated Evaluation Harness & Eval Gate
│   ├── datasets/                       # [W4] Golden Dataset (50–100 cases)
│   │   └── golden_v1.jsonl             # [W4]
│   ├── scorers/                        # [W4] Strategy Pattern evaluators
│   │   ├── exact_match.py              # [W4] Deterministic checks
│   │   ├── json_schema.py              # [W4] Structure validation
│   │   └── llm_judge.py                # [W4] LLM-as-a-Judge scorer
│   ├── runner.py                       # [W4] Runs suite → Accuracy, p50/p95, Cost/1k reqs
│   └── reports/                        # [W4] Comparison tables (Before vs. After)
│
├── tests/                              # [W1-W4] Automated test suite
│   ├── conftest.py                     # [W1] InMemoryJobRepo, FakeJobQueue, FakeLLMClient fixtures
│   ├── unit/                           # [W1-W4] Fast millisecond tests (zero DB / zero API cost)
│   └── integration/                    # [W2-W4] Real Postgres/Redis & end-to-end API tests
│
├── scripts/                            # [W1-W2, W6] API collections, load & chaos scripts
│   ├── api/                            # [W1] Postman/Yaak collections for E2E checks
│   ├── load_test/                      # [W2] Grafana k6 scripts (50–100 VUs, rate-limit check)
│   │   └── jobs_load.js                # [W2]
│   └── chaos/                          # [W6] Fault-injection scripts (429 storm, timeout, Redis kill)
│
├── infra/                              # [W5] Lightweight Terraform for Serverless Deployment
│   └── terraform/                      # [W5] Slim AWS ECS Fargate (or GCP Cloud Run) + Secrets + Storage
│       ├── main.tf
│       ├── variables.tf
│       └── outputs.tf
│
├── docs/                               # Architecture, Roadmaps & TA Artifacts
│   ├── RoadMap_FastTrack.md            # Active 6-week plan
│   ├── STUDY_GUIDE.md                  # Week-by-week topics & curated resources
│   ├── SOLID_and_Patterns.md           # Practical SOLID & 10 patterns guide
│   ├── Git_GitHub_BestPractices.md     # Git, PR & secret hygiene checklist
│   ├── PROJECT_STRUCTURE.md            # This file
│   ├── designs/                        # [W1-W6] Numbered Top-Down Design Briefs (001-..., 002-...)
│   ├── benchmarks/                     # [W2, W4, W5] k6 load test, Eval & Docker cold-start reports
│   ├── postmortems/                    # [W6] Blameless SRE Postmortems
│   └── adr/                            # [W6] Capstone System Design, ADRs & AI FinOps Sheet
│       ├── 001-async-queue-architecture.md
│       ├── 002-serverless-containers-vs-k8s.md
│       ├── system-design.md            # Inference trade-offs & Mermaid diagrams
│       └── finops-unit-economics.md    # 1M requests/month cost breakdown
│
├── AGENTS.md                           # Permanent Top-Down & 20/80 workspace rules
├── .env.example                        # [W1] Required env var names (no real secrets)
├── .gitignore                          # [W1] Strict ignore (.env*, *.pem, *.tfstate*, .venv)
├── .pre-commit-config.yaml             # [W1] ruff format/lint + secret scanning hooks
├── .python-version                     # Python 3.12
├── Dockerfile                          # [W1 dev → W5 hardened multi-stage, non-root, HEALTHCHECK]
├── docker-compose.yml                  # [W1-W3] App + Worker + Postgres + Redis (+ Langfuse)
├── pyproject.toml                      # [W1] Dependencies, ruff & pytest configuration
├── uv.lock                             # [W1] Deterministic lockfile
└── README.md                           # Portfolio showcase (architecture, metrics, links)
```

---

## 2. Dependency Direction Rules (SOLID Enforcement)

Keep imports strictly one-way inside `app/` so business logic stays decoupled and testable in milliseconds:

```mermaid
flowchart LR
    API["app/api/"] --> SVC["app/services/"]
    W["app/workers/"] --> SVC
    SVC --> PROTO["app/services/protocols.py"]
    REPO["app/repositories/"] -.->|implements| PROTO
    GW["app/gateway/"] -.->|implements| PROTO
```

- `api/` **never** imports `asyncpg`, SQL queries, or LLM vendor SDKs directly.
- `services/` depends **only** on `Protocol` interfaces, wired at runtime in `api/dependencies.py` and `workers/settings.py`.
- `gateway/providers/` is the **only** place vendor SDKs (`openai`, `google-genai`, etc.) are imported.

---

## 3. Incremental Build Order (When Each Folder Appears)

| Phase | Weeks | Folders Introduced |
| :--- | :--- | :--- |
| **Phase 1: Async Backend & AI Hardening** | W1–W2 | `app/{core,api,schemas,services,repositories,workers}/`, `tests/`, `scripts/{api,load_test}/`, `docker-compose.yml`, `docs/{designs,benchmarks}/` |
| **Phase 2: AI Platform & Eval Gate** | W3–W4 | `app/gateway/`, `evals/`, `.github/workflows/` |
| **Phase 3: Packaging & Serverless Cloud** | W5 | Hardened `Dockerfile`, `infra/terraform/` |
| **Phase 4: AI Chaos & TA Capstone** | W6 | `scripts/chaos/`, `docs/postmortems/`, `docs/adr/` |
