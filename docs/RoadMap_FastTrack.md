# 6-Week Fast-Track Roadmap: AI Engineer Intern → AI Platform / TA

## 1. Overview & Speedup Strategy
- **Goal:** A focused **6-week** survival roadmap tailored for an **AI Engineer Intern** building production AI endpoints — focusing 100% on skills that are **hard for AI to replace** (Async Reliability, Streaming & Rate Limiting, LLM Gateway, AI Tracing, Eval-Driven CI/CD, Serverless Containers, Chaos Testing, and AI FinOps/Architecture).
- **Target Stack:** **Python** (FastAPI, `asyncio`, Pydantic, PostgreSQL/`asyncpg`, Redis/`ARQ`, `httpx`), **Langfuse/OTel**, **GitHub Actions**, **Docker (`uv`)**, and **Terraform** (AWS ECS Fargate / GCP Cloud Run).
- **The 20/80 AI Rule & Weekly Loop:**
  - **Skim (15–20 min/topic):** Read [STUDY_GUIDE.md](./STUDY_GUIDE.md) links — no manual note-taking.
  - **3-Question Check:** Answer 3 practical scenario questions with the AI to lock in failure modes.
  - **Top-Down Design → 20% AI Scaffold → 80% Review & Break:** Approve the Design Brief (`docs/designs/`), let AI scaffold boilerplate, then interrogate the code, load/chaos-test it, and save measurable evidence in the repo.
- **Cloud Strategy:**
  - **Local First (`$0`):** Weeks 1–4 & 6 run locally with Docker Compose + `k6` + Langfuse.
  - **AWS (`$80` credit) / GCP Cloud Run:** Week 5 deploys a slim serverless container stack via Terraform (`terraform destroy` immediately after verification). Set **AWS Budgets Alerts** at `$10`, `$30`, `$60`.

---

## 2. Phase 1 (Weeks 1–2): Async Backend & AI Endpoint Hardening
- **Project v1:** **Production-Ready Async & Streaming AI Service** (FastAPI + PostgreSQL + Redis/ARQ + SSE Streaming + Rate Limiting + Structured JSON Logs).
- **Cloud Budget:** `$0` (runs locally on Docker Compose).

### Week 1: Fast Scaffolding & Backend Reliability
* [x] **Day 0 Repo Hygiene (Post-`uv init`):**
  * Update `.gitignore` to exclude `.env*` (except `.env.example`), private keys (`*.pem`, `*.key`), and Terraform files (`*.tfstate*`, `.terraform/`, `*.tfvars`), and add a `.env.example` template.
  * Complete `pyproject.toml` (project description, core dependencies, dev dependencies like `ruff` & `pytest`, and tool configs) plus `pre-commit` hooks.
* [x] Use AI to scaffold the Python project structure (FastAPI async, Pydantic, Docker Compose with App + PostgreSQL + Redis) within 1–2 days.
* [x] Review, harden, and master the core mechanics:
  * Clearly distinguish **I/O-bound vs CPU-bound** workloads in Python (`asyncio` Event Loop vs GIL).
  * **Idempotency Key** to prevent duplicate jobs when clients retry.
  * **Graceful Shutdown (`SIGTERM`)** to cleanly close DB/Redis connections when a container stops.
* [x] Integrate a task queue (Redis + `ARQ`): offload heavy work to background workers with **Retry with Exponential Backoff** and a **Dead Letter Queue (DLQ)**.

### Week 2: AI Endpoint Hardening, Streaming & Load Testing
* [ ] **SSE Streaming (`StreamingResponse`):**
  * Add a streaming endpoint for real-time token output.
  * Measure **TTFT** (Time to First Token) and cancel upstream LLM work if the client disconnects mid-stream so tokens are not wasted.
* [ ] **Structured JSON Logging & Request Correlation:**
  * Standardize JSON logs with `request_id` and `job_id` injected via middleware so every log line is traceable.
* [ ] **Redis Rate Limiting & Concurrency Guardrails:**
  * Implement Redis-backed Rate Limiting (Token Bucket or Sliding Window) to protect expensive AI endpoints.
  * Configure explicit timeouts (`httpx`, DB pool sizing) and concurrency limits (`asyncio.Semaphore`).
* [ ] **Local Load Testing (`k6`):**
  * Write a `k6` script simulating 50–100 concurrent users against the local stack, verify `429` rate-limiting behavior, push until bottlenecks appear, and document findings in `docs/benchmarks/`.

### Phase 1 Checkpoint
* [ ] Streaming endpoint measures TTFT and cleanly aborts upstream work on client disconnect.
* [ ] System handles 50–100 concurrent users locally with structured JSON logs, working `429` rate limits, and zero connection-pool leaks.
* [ ] Can clearly explain the full lifecycle `Client → API → Redis Queue → Worker → Postgres` and every potential bottleneck along the path.

---

## 3. Phase 2 (Weeks 3–4): AI Platform, Tracing & Eval-Driven CI/CD
- **Project v2:** **Production LLM Gateway + Tracing + Eval Gate** — wrap Phase 1 into a mini AI Platform.
- **Estimated Cloud Budget:** `~$0–5` (Langfuse runs locally via Docker; optional AWS S3 for Golden Dataset versioning).

### Week 3: LLM Gateway, FinOps & Security Guardrails
* [ ] Build an **LLM Gateway** layer with 4 production-grade capabilities:
  * **Structured Outputs & Guardrails:** Strict JSON schema via Pydantic, PII redaction for emails/phones/API keys, and basic Prompt Injection checks.
  * **Tiered Model Routing:** Route simple requests to small/cheap models and complex requests to stronger models.
  * **Fallback, Circuit Breaker & Token Budget:** Switch automatically to a backup provider/model on `429`/`5xx`, paired with a hard Token Budget Limit to stop runaway retry loops.
  * **Caching & Hybrid Logic:** Redis exact/semantic caching plus deterministic regex/rule-based logic for cases that do not need an LLM.
* [ ] **Dedicated AI Tracing:** Self-host **Langfuse** via Docker with **OpenTelemetry** to trace per-step metrics: TTFT, total latency, retries, token usage, and USD cost per `job_id`.

### Week 4: Eval-Driven CI/CD (Eval Gate)
* [ ] Build a **Golden Dataset** with 50–100 realistic test cases including edge cases and dirty inputs (versioned in repo or AWS S3).
* [ ] Build an automated **Eval Harness** combining deterministic checks and LLM-as-a-Judge to measure 3 metrics:
  * **Accuracy**
  * **Latency (`p50` / `p95`)**
  * **Cost per 1,000 requests**
* [ ] Build a **GitHub Actions CI/CD** workflow with an **Eval Gate**:
  * On PR/push: run `ruff` → unit tests → lightweight Eval suite → **fail CI automatically if Accuracy drops or Cost exceeds threshold**.

### Phase 2 Checkpoint
* [ ] Automated quantitative comparison table (Accuracy / Latency / Cost) across 2 prompt versions or routing strategies.
* [ ] Proven **≥ 30%** reduction in token cost or latency via caching, hybrid logic, or tiered routing.
* [ ] PR fails automatically in GitHub Actions when a bad prompt or config regresses quality or budget.

---

## 4. Phase 3 (Week 5): Production Packaging & Serverless Cloud Deployment
- **Project v3:** Production-hardened container image deployed to a serverless container platform via lightweight Terraform.
- **Estimated AWS Budget:** `~$5–15` (run `terraform destroy` immediately after verification).

### Week 5: Hardened Docker, Serverless Containers & Lightweight Terraform
* [ ] **Production `Dockerfile` Hardening:**
  * Multi-stage build with `uv`, non-root user, slim image, `--no-cache` / cache mount, and `HEALTHCHECK`.
  * Measure image size and **Cold Start** improvement (Before vs. After).
* [ ] **Lightweight Terraform Deployment:**
  * Write a clean, minimal Terraform setup to deploy the container to **AWS ECS Fargate** (or **GCP Cloud Run** Always Free) with secrets injected safely and S3/Cloud Storage for eval artifacts.
  * Practice the full lifecycle cleanly: `terraform plan` → `terraform apply` → verify live `/readyz` & `/jobs` → `terraform destroy` with zero leftover billable resources.
* [ ] **Cloud Run Operational Mastery (Directly for Work):**
  * Master concurrency per instance, min/max instances, cold starts, request timeouts vs. LLM latency, `SIGTERM` (`10s` grace period), and Cloud Run Jobs for async workers.

### Phase 3 Checkpoint
* [ ] Multi-stage `Dockerfile` runs as non-root with noticeably smaller image size and fast startup.
* [ ] `terraform apply` deploys a live serverless endpoint and `terraform destroy` removes 100% of resources cleanly.
* [ ] Can confidently tune Cloud Run / Fargate concurrency, timeouts, and shutdown behavior for AI services at work.

---

## 5. Phase 4 (Week 6): AI Chaos Engineering, Postmortems & TA Capstone
- **Project v4 (Capstone):** **AI Chaos Testing + Blameless Postmortems + System Design, Inference Trade-offs & AI FinOps Sheet**.
- **Cloud Budget:** `$0` (runs locally on Docker Compose + architecture writing).

### Week 6: Chaos Testing, Postmortems & AI System Design (TA Mindset)
* [ ] **AI Chaos Testing:** Deliberately inject **3 real-world AI outages** and diagnose Root Cause using only **Langfuse + Structured JSON Logs**:
  1. Simulate continuous `429 Rate Limit` and `30s` timeouts from the primary LLM provider (verify Circuit Breaker and Fallback keep the service alive).
  2. Inject a Prompt Injection attempt or oversized payload causing a latency/cost spike (verify Guardrails and Token Budget stop it).
  3. Kill Redis mid-load and verify graceful degradation / clean `503` rollback behavior.
* [ ] Write **1–2 Blameless SRE Postmortems** (1 page each): Incident Timeline, Root Cause, Impact, and Action Items.
* [ ] **AI System Design, Inference Economics & ADR (Capstone):**
  * Study **LLM Inference Trade-offs**: Prefill vs. Decode, **TTFT vs. TPOT**, **KV-Cache**, Continuous Batching (`vLLM`), and when to Self-Host GPUs vs. use Managed APIs.
  * Author a 3–4 page **System Design & ADR** document under `docs/adr/`:
    * Architecture diagrams (Mermaid).
    * Key ADRs (Async Queue vs. Sync HTTP, Serverless Cloud Run/Fargate vs. K8s, Tiered Routing + Caching).
    * **AI FinOps Sheet:** Unit economics for **1 million requests/month** (Before vs. After optimizations).
  * Practice defending the architecture in **15 minutes** (mock Architecture Review).

### Phase 4 Checkpoint
* [ ] Diagnose root cause of simulated AI outages via Langfuse + JSON logs in **< 3 minutes**.
* [ ] Polished GitHub repository: clear README, `k6` benchmark report, Eval comparison table, hardened Docker + Terraform, Postmortems, and Capstone System Design & FinOps ADR.

---

## 6. Intern Playbook (Immediate Leverage at Work)
Turn these 6 weeks into direct signals for full-time conversion — zero cloud console access required:
1. **Production-Grade AI PRs (Weeks 1–2):** Every FastAPI endpoint PR ships with Pydantic validation, Structured JSON Logging (`request_id`), explicit external API timeouts, SSE disconnect handling, and non-blocking `async` code.
2. **Attach a Mini Eval to Prompt/AI PRs (Weeks 3–4):** Run a quick local eval over 20–30 cases and paste a *Before vs. After* Accuracy / Latency / Token table directly into the PR description.
3. **Ask Sharp Cloud Run Questions (Week 5):**
   - *"What concurrency and request timeout are configured on Cloud Run for this AI endpoint so I can tune `httpx` timeouts and `asyncio.Semaphore` accurately?"*
   - *"When Cloud Run scales down an instance (`10s` `SIGTERM` grace period), how should we handle in-flight streaming or background LLM calls?"*
