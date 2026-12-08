# Target Project Structure (End-of-Roadmap Blueprint)

> This document shows what the repository will look like once all 8 weeks of [RoadMap_FastTrack.md](./RoadMap_FastTrack.md) are completed.
> **Rule:** Do **not** create all folders upfront. Introduce each directory only in the week marked (`[W1]`–`[W8]`) to avoid empty boilerplate.

---

## 1. Full Repository Tree

```text
survive-in-ai-era/
├── .github/
│   └── workflows/
│       └── ci.yml                      # [W4] Unit tests → Eval Gate → Docker build → Deploy
│
├── app/                                # Core Python application package
│   ├── __init__.py                     # [W1]
│   ├── main.py                         # [W1] FastAPI app entrypoint, lifespan (SIGTERM graceful shutdown)
│   ├── core/                           # [W1] Cross-cutting infrastructure & config
│   │   ├── config.py                   # [W1] Pydantic Settings (env vars, pool sizes, budgets)
│   │   ├── logging.py                  # [W4] Structured JSON logging + request_id / job_id context
│   │   ├── metrics.py                  # [W4] Prometheus counters & histograms (RPS, latency, tokens)
│   │   ├── database.py                 # [W1] asyncpg / SQLAlchemy connection pool setup
│   │   └── redis.py                    # [W1] Redis client & ARQ pool setup
│   │
│   ├── api/                            # [W1] HTTP layer ONLY (SRP: parsing, validation, status codes)
│   │   ├── dependencies.py             # [W1] FastAPI Depends wiring (DIP)
│   │   ├── middleware/
│   │   │   ├── request_id.py           # [W4] Inject X-Request-ID into logs & responses
│   │   │   └── rate_limit.py           # [W2] Redis Token Bucket / Sliding Window rate limiter
│   │   └── routes/
│   │       ├── health.py               # [W1] /healthz (liveness) & /readyz (DB/Redis readiness)
│   │       └── jobs.py                 # [W1] POST /jobs (Idempotency-Key), GET /jobs/{id}
│   │
│   ├── schemas/                        # [W1] Pydantic request/response & domain DTOs
│   │   ├── job.py                      # [W1] JobCreate, JobResponse, JobStatus
│   │   └── llm.py                      # [W3] Normalized LLMRequest, LLMResponse, StructuredOutput
│   │
│   ├── services/                       # [W1] Business logic & orchestration (depends on Protocols)
│   │   ├── protocols.py                # [W1] typing.Protocol interfaces (JobRepository, LLMProvider)
│   │   └── job_service.py              # [W1] Job creation, idempotency check, webhook dispatch
│   │
│   ├── repositories/                   # [W1] Data access ONLY (Repository Pattern)
│   │   ├── job_repository.py           # [W1-W2] Postgres queries + EXPLAIN ANALYZE optimizations
│   │   └── migrations/                 # [W1-W2] SQL / Alembic schema & composite index migrations
│   │
│   ├── workers/                        # [W1] Background queue consumers (ARQ)
│   │   ├── settings.py                 # [W1] ARQ WorkerSettings, concurrency, SIGTERM handling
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
│       │   ├── tracing.py              # [W3] Langfuse / OpenTelemetry spans (TTFT, tokens)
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
│   ├── datasets/                       # [W4] Golden Dataset (50–100 cases, synced with AWS S3)
│   │   └── golden_v1.jsonl             # [W4]
│   ├── scorers/                        # [W4] Strategy Pattern evaluators
│   │   ├── exact_match.py              # [W4] Deterministic checks
│   │   ├── json_schema.py              # [W4] Structure validation
│   │   └── llm_judge.py                # [W4] LLM-as-a-Judge scorer
│   ├── runner.py                       # [W4] Runs suite → outputs Accuracy, p50/p95, Cost/1k reqs
│   └── reports/                        # [W4] Comparison tables (Before vs. After)
│
├── tests/                              # [W1-W4] Automated test suite
│   ├── conftest.py                     # [W1] InMemoryJobRepo & FakeLLMClient fixtures (DIP)
│   ├── unit/                           # [W1-W4] Fast millisecond tests (zero DB / zero API cost)
│   └── integration/                    # [W2-W4] Real Postgres/Redis & end-to-end API tests
│
├── scripts/                            # [W2, W7] Utility, benchmarking & chaos scripts
│   ├── seed_db.py                      # [W2] Seed 500,000 synthetic rows for EXPLAIN ANALYZE
│   ├── load_test/                      # [W2, W6] Grafana k6 scripts (50–100 VUs, HPA trigger)
│   │   └── jobs_load.js                # [W2]
│   └── chaos/                          # [W7] Fault-injection scripts (DB kill, 429 storm, huge payload)
│
├── infra/                              # [W4-W6] Infrastructure as Code, K8s & Observability
│   ├── observability/                  # [W3-W4] Local/EC2 monitoring stack configs
│   │   ├── prometheus.yml              # [W4] Scrape targets
│   │   ├── grafana/                    # [W4] Provisioned dashboards (RPS, p95, errors, token spend)
│   │   └── Caddyfile                   # [W4] Reverse proxy with automatic HTTPS
│   ├── terraform/                      # [W5] AWS IaC (VPC, Subnets, RDS, ALB, ECS Fargate/EC2, S3)
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   ├── outputs.tf
│   │   ├── backend.tf                  # [W5] S3 Remote State
│   │   └── modules/
│   │       ├── network/                # [W5] VPC, Public/Private Subnets, IGW, NAT, Security Groups
│   │       ├── database/               # [W5] Private AWS RDS PostgreSQL
│   │       └── compute/                # [W5] ALB + ECS Fargate (or EC2) + S3
│   └── k8s/                            # [W6] Local Kubernetes manifests (kind / k3s)
│       ├── configmap.yaml
│       ├── secret.example.yaml
│       ├── api-deployment.yaml         # [W6] Resource requests/limits, probes
│       ├── worker-deployment.yaml
│       ├── redis.yaml
│       ├── service.yaml
│       ├── ingress.yaml
│       └── hpa.yaml                    # [W6] HorizontalPodAutoscaler
│
├── docs/                               # Architecture, Roadmaps & TA Artifacts
│   ├── RoadMap_FastTrack.md            # Active 8-week plan
│   ├── RoadMap.md                      # Archived 4-month plan
│   ├── SOLID_and_Patterns.md           # Practical SOLID & 10 patterns guide
│   ├── Git_GitHub_BestPractices.md     # Git, PR & secret hygiene checklist
│   ├── PROJECT_STRUCTURE.md            # This file
│   ├── benchmarks/                     # [W2, W4] EXPLAIN ANALYZE & k6 load test reports
│   ├── postmortems/                    # [W7] 2 Blameless SRE Postmortems
│   │   ├── 001-db-pool-exhaustion.md
│   │   └── 002-llm-provider-outage.md
│   └── adr/                            # [W8] Capstone System Design, ADRs & FinOps Sheet
│       ├── 001-async-queue-architecture.md
│       ├── 002-cloud-run-vs-k8s.md
│       ├── system-design.md            # 10x scaling plan & Mermaid diagrams
│       └── finops-unit-economics.md    # 1M requests/month cost breakdown
│
├── .env.example                        # [W1] Required env var names (no real secrets)
├── .gitignore                          # [W1] Strict ignore (.env*, *.pem, *.tfstate*, .venv)
├── .pre-commit-config.yaml             # [W1] ruff format/lint + secret scanning hooks
├── .python-version                     # Python 3.12
├── Dockerfile                          # [W4] Multi-stage, non-root, slim, HEALTHCHECK
├── docker-compose.yml                  # [W1-W4] App + Worker + Postgres + Redis (+ Langfuse/Grafana profiles)
├── pyproject.toml                      # [W1] Dependencies, ruff & pytest configuration
├── uv.lock                             # [W1] Deterministic lockfile
└── README.md                           # Portfolio showcase (architecture, metrics, links)
```

---

## 2. Dependency Direction Rules (SOLID Enforcement)

Keep imports strictly one-way inside `app/` so business logic stays decoupled and testable in milliseconds:

```text
api/ ──▶ services/ ──▶ services/protocols.py (Abstractions)
                           ▲            ▲
                           │            │
                   repositories/     gateway/
                  (Postgres/Redis)  (LLM SDKs)

workers/ ──▶ services/
```

- `api/` **never** imports `asyncpg`, SQL queries, or LLM vendor SDKs directly.
- `services/` depends **only** on `Protocol` interfaces, wired at runtime in `api/dependencies.py` and `workers/settings.py`.
- `gateway/providers/` is the **only** place vendor SDKs (`openai`, `google-genai`, etc.) are imported.

---

## 3. Incremental Build Order (When Each Folder Appears)

| Phase | Weeks | Folders Introduced |
| :--- | :--- | :--- |
| **Phase 1: Backend & DB** | W1–W2 | `app/{core,api,schemas,services,repositories,workers}/`, `tests/`, `scripts/seed_db.py`, `scripts/load_test/`, `docker-compose.yml`, `docs/benchmarks/` |
| **Phase 2: AI Platform & CI/CD** | W3–W4 | `app/gateway/`, `evals/`, `.github/workflows/`, `Dockerfile`, `infra/observability/` |
| **Phase 3: IaC & K8s** | W5–W6 | `infra/terraform/`, `infra/k8s/` |
| **Phase 4: Chaos & TA Capstone** | W7–W8 | `scripts/chaos/`, `docs/postmortems/`, `docs/adr/` |
