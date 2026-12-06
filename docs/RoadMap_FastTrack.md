# 8-Week Fast-Track Roadmap: AI Engineer Intern → Systems / AI Platform / TA

## 1. Overview & Speedup Strategy
* **Goal:** Compress the original 4-month roadmap into **8 weeks (2 months)**, focusing 100% on skills that are **hard for AI to replace** (System Reliability, AI FinOps, Eval-Driven CI/CD, Observability, IaC/Networking, Chaos Testing, and Architecture Trade-offs).
* **Target Stack:** **Python** (FastAPI, `asyncio`, Pydantic, PostgreSQL/`asyncpg`, Redis/`ARQ` or `Celery`) — directly aligned with the company's stack.
* **The 20/80 AI Rule (Mandatory for Speed):**
  * **20% of time:** Use AI agents to rapidly scaffold boilerplate (CRUD, `Dockerfile`, GitHub Actions YAML, Terraform HCL, K8s manifests, `k6` scripts). **Do not spend an entire week hand-typing syntax.**
  * **80% of time:** Act as **Reviewer & Breaker** — understand every architectural line AI generated, measure performance (`EXPLAIN ANALYZE`, `k6`, Tracing), deliberately break the system (Chaos Testing), eliminate bottlenecks, and write engineering artifacts (Postmortems, ADRs).
* **Cloud Strategy (Optimized for `$80` AWS Credit, No GCP Credit Required):**
  * **AWS (`$80` across 8 weeks):** Primary hands-on cloud (EC2, S3, VPC, RDS, ALB, and **ECS Fargate** to master the serverless container model equivalent to GCP Cloud Run). **Mandatory:** Set **AWS Budgets Alerts** on Day 1 at `$10`, `$30`, `$60`, and always run `terraform destroy` when not actively testing.
  * **GCP (Zero cost / No credit needed):** Map AWS architectural concepts directly to **GCP Cloud Run** to apply at work. Optionally deploy a lightweight version to **GCP Always Free** in Week 6 if a billing card is available (not required).
  * **GCP ACE Certification:** Defer exam prep until after Week 8 so it doesn't dilute hands-on engineering time.
* **Time Budget (~18–20 hrs/week):**
  * **Mon – Thu (1.5–2 hrs/evening):** Core theory, reading docs, reviewing AI-generated code & architecture.
  * **Fri:** Rest or note down architecture questions observed during the internship.
  * **Sat (6 hrs):** Deep work — build core features and infrastructure.
  * **Sun (6 hrs):** Load test, Chaos test, measure Checkpoints, and write documentation (Postmortem/ADR).

---

## 2. Phase 1 (Weeks 1–2): Core Backend Systems, PostgreSQL & Load Bottlenecks
* **Project v1:** **Async AI Document/Data Processing Service** (FastAPI + PostgreSQL + Redis Queue/Worker + Webhook).
* **Estimated AWS Budget:** `~$5` (spin up 1 EC2 `t3.small` at the end of Week 2 for v1 load testing, then stop/terminate).

### Week 1: Fast Scaffolding (20%) & Backend Reliability (80%)
* [ ] **Day 0 Repo Hygiene (Post-`uv init`):**
  * Update `.gitignore` to exclude `.env*` (except `.env.example`), private keys (`*.pem`, `*.key`), and Terraform files (`*.tfstate*`, `.terraform/`, `*.tfvars`), and add a `.env.example` template.
  * Complete `pyproject.toml` (project description, core dependencies, dev dependencies like `ruff` & `pytest`, and tool configs) plus `pre-commit` hooks.
* [ ] Use AI to scaffold the Python project structure (FastAPI async, Pydantic, Docker Compose with App + PostgreSQL + Redis) within 1–2 days.
* [ ] Review, harden, and master the core mechanics:
  * Clearly distinguish **I/O-bound vs CPU-bound** workloads in Python (`asyncio` Event Loop vs GIL — never block the event loop when calling LLMs/DB).
  * **Idempotency Key** (prevent duplicate jobs when clients retry).
  * **Graceful Shutdown (`SIGTERM`)**: cleanly close DB/Redis connections when a container stops (critical for both ECS Fargate and GCP Cloud Run).
* [ ] Integrate a task queue (Redis + `ARQ` or `Celery`): offload LLM calls to background workers, implement **Retry with Exponential Backoff** and a **Dead Letter Queue (DLQ)**.

### Week 2: PostgreSQL Performance, Rate Limiting & Load Testing
* [ ] Design the relational schema (`jobs`, `job_logs`, `results`); understand **Connection Pooling** (`asyncpg` / SQLAlchemy pool sizing) and **Transaction Isolation Levels**.
* [ ] Seed **500,000 synthetic rows**, run `EXPLAIN ANALYZE` to find and optimize **3 slow queries** using B-Tree / Composite Indexes.
* [ ] Implement Redis-backed **Rate Limiting** (Token Bucket / Sliding Window) to protect the API.
* [ ] Write `k6` load test scripts (50–100 concurrent users), deploy v1 to **AWS EC2 `t3.small`** (configure SSH, Security Group), push load until real bottlenecks appear, document findings, and terminate EC2.

### Phase 1 Checkpoint
* [ ] System handles 50–100 concurrent users without timeouts or exhausting DB connection pools.
* [ ] 3 queries on the 500,000-row table run in `< 50ms` after indexing.
* [ ] Can clearly explain the full lifecycle `Client → API → Redis Queue → Worker → Postgres` and every potential bottleneck along the path.

---

## 3. Phase 2 (Weeks 3–4): AI Platform, Observability & Eval-Driven CI/CD
* **Project v2:** **Production AI Gateway + Tracing + Eval Gate** — wrap Phase 1 into a modern mini AI Platform.
* **Estimated AWS Budget:** `~$15–20` (EC2 + S3 for Golden Dataset & Eval reports).

### Week 3: AI Gateway, FinOps & Security Guardrails
* [ ] Build an **LLM Gateway** layer with 4 production-grade capabilities:
  * **Structured Outputs** (strict JSON schema via Pydantic) + **Input/Output Guardrails** (basic PII redaction for emails/phones/keys and basic Prompt Injection checks).
  * **Tiered Model Routing:** Route simple requests to small/cheap models and complex requests to stronger models.
  * **Fallback & Circuit Breaker:** Automatically switch to a backup provider/model on `429`/`5xx`, paired with a **Token Budget Limit** (prevent runaway retry loops from draining API credits).
  * **Caching / Hybrid Logic:** Use Redis caching (exact or semantic) + deterministic regex/rule-based logic for cases that don't need an LLM.
* [ ] **Dedicated AI Tracing:** Self-host **Langfuse** (or **Arize Phoenix**) via Docker with **OpenTelemetry** to trace per-step metrics: TTFT (Time to First Token), total latency, retries, token usage, and cost per `job_id`.

### Week 4: Eval-Driven CI/CD & Infra Observability
* [ ] Build a **Golden Dataset** (50–100 real-world test cases including edge cases and dirty data), versioned on **AWS S3**.
* [ ] Build an automated **Eval Harness** (deterministic checks + LLM-as-a-Judge) measuring 3 metrics: **Accuracy**, **Latency (p50/p95)**, and **Cost per 1,000 requests**.
* [ ] Harden the `Dockerfile` (Multi-stage build, non-root user, slim image to minimize **Cold Start** — crucial for Cloud Run/Fargate, plus `HEALTHCHECK`).
* [ ] Build a **GitHub Actions CI/CD** pipeline with an **Eval Gate**: on PR/push → run unit tests → run lightweight Eval suite → **fail CI automatically if Accuracy drops or Cost exceeds threshold** → build Docker image → deploy to AWS EC2 (behind Nginx/Caddy with HTTPS).
* [ ] Standardize **Structured Logging (JSON)** with `request_id`/`job_id`, and deploy **Prometheus + Grafana** tracking RPS, error rates (4xx/5xx), p95 latency, CPU/RAM, and daily token spend.

### Phase 2 Checkpoint
* [ ] Automated quantitative comparison table (Accuracy / Latency / Cost) across 2 prompt versions or routing strategies.
* [ ] Proven **≥ 30%** reduction in token cost or latency via caching / hybrid logic / routing on the test suite.
* [ ] Wipe all containers on the server and rebuild the entire system via CI/CD in **< 10 minutes**.

---

## 4. Phase 3 (Weeks 5–6): Infrastructure as Code (Terraform), Serverless Containers & K8s
* **Project v3:** Provision the entire project stack on AWS via Terraform + run Kubernetes locally.
* **Estimated AWS Budget:** `~$35–45` (utilize remaining `$80` credit; always run `terraform destroy` at the end of each lab session).

### Week 5: Cloud Networking & Full-Stack Terraform on AWS
* [ ] Master Cloud Networking fundamentals: **VPC, Public/Private Subnets, Route Tables, Internet Gateway, NAT Gateway, Security Groups**.
* [ ] Master Terraform fundamentals: Providers, Resources, Variables, Outputs, and **Remote State on S3**.
* [ ] Write Terraform to provision the full production stack on AWS:
  * **AWS RDS (PostgreSQL)** inside a **Private Subnet** (no public IP).
  * **Application Load Balancer (ALB)** in a Public Subnet.
  * **App Container** running on **EC2** or **AWS ECS Fargate** (serverless containers — closest mental model to **GCP Cloud Run** at work).
  * **S3 Bucket** for datasets and eval artifacts.
* [ ] Practice the full lifecycle: `terraform plan` → `terraform apply` → verify live system → `terraform destroy` cleanly (double-check AWS Billing for leftover resources).

### Week 6: Kubernetes Internals (Local) & Mapping to GCP Cloud Run
* [ ] Learn K8s architecture: Control Plane (API Server, Scheduler, etcd) and Worker Node (Kubelet, Container Runtime).
* [ ] Spin up a free local K8s cluster using **`kind` or `k3s`**.
* [ ] Use AI to help draft manifests (`Deployment`, `Service`, `ConfigMap`, `Secret`, `Ingress`, `HPA`), focusing hands-on effort on the hard parts:
  * Configure **Resource Requests/Limits** and **HorizontalPodAutoscaler (HPA)**, then fire `k6` to watch Pods autoscale.
  * Intentionally trigger and debug 3 classic K8s failures: **`OOMKilled`**, **`CrashLoopBackOff`**, and **broken Service DNS**.
* [ ] **AWS ↔ GCP Architecture Mapping (For Work):**
  * `AWS ECS Fargate / App Runner` ↔ **GCP Cloud Run** (study concurrency per instance, min/max instances, cold starts, and Cloud Run Jobs for async workers).
  * `AWS RDS` ↔ **Cloud SQL** | `AWS S3` ↔ **Cloud Storage** | `AWS ALB` ↔ **Cloud Load Balancing** | `IAM Role` ↔ **GCP Service Account**.
  * *(Optional)* If you have a card for GCP Always Free (`$0`), deploy a slim version of the LLM Gateway to **GCP Cloud Run**.

### Phase 3 Checkpoint
* [ ] `terraform apply` spins up a clean Public/Private VPC production stack on AWS, and `terraform destroy` tears down 100% of resources.
* [ ] Application runs reliably on local K8s, autoscales under load, and you can diagnose Pod failures using `kubectl describe` / `kubectl logs`.
* [ ] All AWS resources cleaned up before credit expiration.

---

## 5. Phase 4 (Weeks 7–8): Chaos Engineering, SRE Postmortems & AI System Design (TA Mindset)
* **Project v4 (Capstone):** **SRE Postmortems + System Design & ADR + AI FinOps Sheet** — the artifacts that separate Platform Engineers / TAs from coders.
* **Cloud Budget:** `$0` (runs locally on Docker / `kind` + architecture writing).

### Week 7: Chaos Testing & Blameless Postmortems
* [ ] Deliberately inject **3 real-world failures** and diagnose Root Cause using only **Grafana + Langfuse + Structured Logs**:
  1. Kill PostgreSQL mid-load or exhaust the DB connection pool.
  2. Simulate continuous `429 Rate Limit` / 30s timeouts from the primary LLM Provider (verify Circuit Breaker & Fallback save the system).
  3. Inject a Prompt Injection attempt or oversized payload causing a latency/cost spike.
* [ ] Write **2 Blameless SRE Postmortems** (1 page each): Incident Timeline, Root Cause, Impact, and Concrete Action Items to prevent recurrence.

### Week 8: AI System Design, FinOps & ADR (Capstone)
* [ ] Study 4 core System Design problems: **Distributed Rate Limiter**, **Large-Scale Async Job Queue**, **LLM Caching & Routing Architecture**, and **Inference Trade-offs (vLLM / KV-Cache / TTFT vs TPOT — when to Self-Host GPUs vs use Managed APIs)**.
* [ ] Write a 3–4 page **System Design & ADR (Architecture Decision Record)** for your system:
  * Architecture diagrams (Mermaid / Excalidraw).
  * Key ADRs: Why decouple workers with a Queue? Why choose Cloud Run/Fargate over self-managed K8s initially?
  * **AI FinOps Sheet (Unit Economics):** Estimate infra + token costs for **1 million requests/month** (before and after caching/routing optimizations).
  * **10x Traffic Scaling Plan:** DB Read Replicas, Partitioning, Multi-provider fallback, and Security boundaries.
* [ ] Practice presenting and defending this document in **15 minutes** (mock Architecture Review with a Senior/TA).

### Phase 4 Checkpoint
* [ ] Identify root cause of simulated outages via Dashboards + Logs in **< 3 minutes**.
* [ ] Polished GitHub Repository (clear README, Load Test numbers, Eval Reports, Terraform code, 2 Postmortems, and 1 System Design & ADR document).

---

## 6. Intern Playbook (Boost Full-Time Conversion WITHOUT Cloud Access)
Since interns rarely get direct access to company Cloud accounts, turn these 8 weeks into immediate leverage within your code scope:
1. **Raise your PRs to Production Grade:** Every Python PR you submit should have Pydantic validation, Structured Logging (JSON), proper timeouts/retries on external API calls, and non-blocking async code. Seniors will immediately see Junior+ engineering maturity.
2. **Attach a Mini Eval to your AI Tasks:** Whenever you modify a prompt or AI flow, run a quick local script over 20–30 test cases (measuring latency & tokens) and paste a *Before vs. After* table into your PR description. Zero cloud permissions required, massive signal.
3. **Ask Sharp Architectural Questions (Learn the Company's Infra via Seniors):** Instead of asking for GCP console access, ask questions tied directly to your code:
   * *"What concurrency and timeout settings are we using for this service on Cloud Run so I can size the Python connection pool and request timeouts accurately?"*
   * *"When Cloud Run scales down an instance, do we need to handle `SIGTERM` gracefully for in-flight tasks here?"*
4. **Regarding GCP ACE:** Only consider taking it **after completing these 8 weeks**. With real architectural intuition already built, exam prep will take just 2–3 weeks instead of rote memorization.
