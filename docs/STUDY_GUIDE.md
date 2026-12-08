# 8-Week Study Guide & Curated Resources

> Companion guide to [RoadMap_FastTrack.md](./RoadMap_FastTrack.md).
> For each week, this answers two concrete questions: **what exact concepts to master** (no vague buzzwords) and **where to learn them** in your 1.5–2h weekday study slots (Mon–Thu).

---

## How to Use This Guide (Anti-Tutorial-Hell Rule)

1. **Mon–Thu (1.5–2h/evening):** Read **only** the listed links for the current week. Take brief notes on failure modes and trade-offs — do **not** watch 10-hour courses.
2. **Sat–Sun (Deep Work):** Apply those exact concepts to the repo, break them on purpose, and measure the numbers.
3. **Rule of Depth:** If you already know a topic from work, skip the intro and jump straight to the **Edge Cases / Failure Modes** bullet.

---

## Week 1: Python Async, FastAPI Reliability, Idempotency & Queues

### What Specifically to Learn
- **Python `asyncio` & FastAPI concurrency:** How the Event Loop works vs GIL; why calling a blocking library (`requests`, sync `psycopg2`, heavy CPU loop) inside `async def` freezes the entire API; difference between `async def` vs `def` routes in FastAPI.
- **Graceful Shutdown (`SIGTERM`):** What happens when Docker / ECS / Cloud Run stops a container; using FastAPI `lifespan` to stop accepting new work and cleanly close DB/Redis pools.
- **Idempotency Pattern:** Handling duplicate `POST /jobs` requests via `Idempotency-Key` header, atomic check-and-insert (`ON CONFLICT` / Redis `SET NX`), and returning the original `job_id`.
- **Async Task Queues (`ARQ`):** Producer vs Worker separation, Redis-backed job serialization, Retry with Exponential Backoff, and Dead Letter Queue (DLQ) for permanently failed jobs.

### Where to Learn
- FastAPI Official Docs — [Concurrency and async / await](https://fastapi.tiangolo.com/async/) & [Lifespan Events](https://fastapi.tiangolo.com/advanced/events/) *(~45 min)*
- Real Python — [Async IO in Python: A Complete Walkthrough](https://realpython.com/async-io-python/) *(skim for Event Loop mental model)*
- Stripe Engineering Blog — [Designing robust and predictable APIs with idempotency](https://stripe.com/blog/idempotency) *(must-read, ~15 min)*
- ARQ Documentation — [ARQ Official Docs](https://arq-docs.helpmanual.io/) *(focus on `WorkerSettings`, `retry`, `max_tries`, `on_shutdown`)*
- 12-Factor App — [Factor IX: Disposability](https://12factor.net/disposability) *(~5 min)*

---

## Week 2: PostgreSQL Performance, Connection Pooling, Rate Limiting & Load Testing

### What Specifically to Learn
- **B-Tree & Composite Indexes:** Leftmost prefix rule (why an index on `(status, created_at)` helps `WHERE status = ? ORDER BY created_at` but NOT `WHERE created_at > ?` alone), Index-Only Scans, and when indexes *hurt* write performance.
- **Reading `EXPLAIN (ANALYZE, BUFFERS)`:** Distinguishing `Seq Scan` vs `Index Scan` vs `Bitmap Heap Scan`, `actual time`, `rows removed by filter`, and `Buffers: shared hit` vs `read`.
- **Connection Pooling & Isolation:** Why opening a new Postgres connection per request kills latency; sizing `asyncpg` pools (`min_size`, `max_size`) against Postgres `max_connections`; `Read Committed` vs `Repeatable Read`.
- **Redis Rate Limiting:** Token Bucket vs Sliding Window Log/Counter; why rate-limit check-and-increment must be atomic (Redis pipeline / Lua script).
- **Load Testing (`k6`):** Virtual Users (VUs), ramp-up stages, reading `p95`/`p99` latency vs error rate, finding the saturation point.

### Where to Learn
- **Use The Index, Luke!** — [Chapters 1–3 (Anatomy of an Index, The Where Clause, Performance)](https://use-the-index-luke.com/) *(best free SQL indexing guide)*
- PostgreSQL Official Docs — [Using EXPLAIN](https://www.postgresql.org/docs/current/using-explain.html) & [Transaction Isolation](https://www.postgresql.org/docs/current/transaction-iso.html)
- Dalibo — [EXPLAIN Visualizer](https://explain.dalibo.com/) *(paste your `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` output here)*
- Redis Docs — [Rate Limiting Overview](https://redis.io/glossary/rate-limiting/)
- Grafana k6 Docs — [Get Started & Test Lifecycle](https://grafana.com/docs/k6/latest/)

---

## Week 3: LLM Gateway, FinOps, Guardrails, Resilience & AI Tracing

### What Specifically to Learn
- **Resilience Patterns:** Circuit Breaker state machine (`Closed → Open → Half-Open`), Exponential Backoff with **Full Jitter** (avoiding Thundering Herd on `429`), and Fallback across providers.
- **AI FinOps & Routing:** Exact vs Semantic Caching (Redis), Hybrid deterministic rules (regex before LLM), Tiered Model Routing (small/cheap model for simple tasks, frontier model for hard ones), and hard Token Budget limits.
- **Security Guardrails:** Input length caps, PII redaction (emails, phone numbers, API keys), basic Prompt Injection defenses, and strict JSON output enforcement via Pydantic.
- **AI Tracing (OpenTelemetry + Langfuse):** Trace vs Span hierarchy, tracking **TTFT** (Time to First Token), total latency, retries, token usage, and USD cost per `job_id`.

### Where to Learn
- AWS Architecture Blog — [Exponential Backoff And Jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/) *(short, classic)*
- Martin Fowler — [Circuit Breaker](https://martinfowler.com/bliki/CircuitBreaker.html) *(~10 min)*
- Anthropic Engineering — [Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents) *(practical patterns for routing & structured workflows)*
- OWASP — [Top 10 for LLM Applications](https://genai.owasp.org/llm-top-10/) *(focus on LLM01: Prompt Injection & LLM02: Sensitive Info Disclosure)*
- Langfuse Docs — [Tracing & OpenTelemetry Integration](https://langfuse.com/docs/tracing)

---

## Week 4: Eval-Driven CI/CD, Docker Hardening & Infra Observability

### What Specifically to Learn
- **LLM Evaluations:** Designing a Golden Dataset (happy path + edge cases + dirty inputs), Deterministic scorers (exact match, JSON schema) vs LLM-as-a-Judge (binary pass/fail rubrics to reduce judge noise), tracking Accuracy / p95 Latency / Cost per 1,000 requests.
- **Production Docker:** Multi-stage builds with `uv`, `.dockerignore`, layer caching order (install deps before copying app code), non-root `USER`, slim base images (for fast Cold Starts), and `HEALTHCHECK`.
- **GitHub Actions Eval Gate:** Workflow triggers (`pull_request`, `push`), `secrets`, running pytest + lightweight eval script and exiting non-zero if accuracy drops or cost spikes.
- **Reverse Proxy & Observability:** Caddy automatic HTTPS (`Caddyfile`), Structured JSON logging with `request_id`/`job_id`, Prometheus metric types (`Counter`, `Gauge`, `Histogram`) and PromQL `histogram_quantile(0.95, ...)`.

### Where to Learn
- Hamel Husain — [Your AI Product Needs Evals](https://hamel.dev/blog/posts/evals/) *(the gold-standard practical guide)*
- OpenAI Docs — [Evaluation Best Practices](https://platform.openai.com/docs/guides/evals)
- Astral `uv` Docs — [Using uv in Docker](https://docs.astral.sh/uv/guides/integration/docker/) *(copy-pasteable multi-stage pattern)*
- Docker Official Docs — [Building Best Practices](https://docs.docker.com/build/building/best-practices/)
- Caddy Docs — [Reverse Proxy Quick Start](https://caddyserver.com/docs/quick-starts/reverse-proxy)
- Prometheus Docs — [Metric Types](https://prometheus.io/docs/concepts/metric_types/) & [Querying Basics](https://prometheus.io/docs/prometheus/latest/querying/basics/)

---

## Week 5: Cloud Networking (VPC) & Terraform IaC on AWS

### What Specifically to Learn
- **AWS VPC Networking:** CIDR blocks (`/16` VPC → `/24` subnets), Public vs Private Subnets, Internet Gateway (IGW), NAT Gateway, Route Tables, and stateful Security Groups (SG-to-SG rules so RDS only accepts traffic from App SG).
- **Terraform Core:** Providers, Resources, Variables, Outputs, Modules, Remote State on S3, and the safe lifecycle (`fmt` → `validate` → `plan` → `apply` → `destroy`).
- **Serverless Containers (ECS Fargate):** Task Definitions, Services, ALB Target Groups, and how Fargate maps to GCP Cloud Run.
- **Cost Traps to Watch:** NAT Gateway (~`$0.045/hr`), running RDS instances, and unattached Elastic IPs — always verify zero leftover resources after `terraform destroy`.

### Where to Learn
- HashiCorp Developer — [Terraform AWS Get Started Tutorials](https://developer.hashicorp.com/terraform/tutorials/aws-get-started) *(hands-on, ~2–3 hrs)*
- AWS VPC Docs — [How Amazon VPC Works](https://docs.aws.amazon.com/vpc/latest/userguide/how-it-works.html) *(focus on Public/Private subnet diagrams)*
- AWS ECS Docs — [AWS Fargate for Amazon ECS](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/AWS_Fargate.html)

---

## Week 6: Kubernetes Internals (Local) & Mapping to GCP Cloud Run

### What Specifically to Learn
- **K8s Architecture:** Control Plane (`kube-apiserver`, `etcd`, `kube-scheduler`, `kube-controller-manager`) vs Worker Node (`kubelet`, `kube-proxy`, container runtime).
- **Core Objects:** `Deployment`, `Service` (ClusterIP / NodePort), `ConfigMap`, `Secret`, `Ingress`, `HorizontalPodAutoscaler (HPA)` + `metrics-server`.
- **Resource Management & Debugging:** `requests` vs `limits` (CPU throttling vs Memory `OOMKilled`), Liveness vs Readiness probes, CoreDNS (`<service>.<namespace>.svc.cluster.local`), and diagnosing `CrashLoopBackOff`, `OOMKilled`, `ImagePullBackOff` via `kubectl describe` & `kubectl logs --previous`.
- **GCP Cloud Run Mental Model:** Concurrency per container instance, min/max instances, cold starts, CPU throttling outside requests, and Cloud Run Jobs for async workers.

### Where to Learn
- Kubernetes Official Docs — [Kubernetes Components](https://kubernetes.io/docs/concepts/overview/components/) & [Debug Running Pods](https://kubernetes.io/docs/tasks/debug/debug-application/debug-pods/)
- `kind` — [Quick Start](https://kind.sigs.k8s.io/docs/user/quick-start/)
- Learnk8s — [A Visual Guide on Troubleshooting Kubernetes Deployments](https://learnk8s.io/troubleshooting-deployments) *(bookmark this flowchart)*
- Google Cloud Docs — [Cloud Run Container Runtime Contract](https://cloud.google.com/run/docs/container-contract)

---

## Week 7: Chaos Engineering & Blameless SRE Postmortems

### What Specifically to Learn
- **Chaos Testing Method:** Define steady state → hypothesize behavior under failure → inject fault (kill DB, saturate pool, force `429`/30s timeouts, send oversized/injection payload) → measure **MTTD** (Time to Detect) & **MTTR** (Time to Recover).
- **Signal Correlation:** Jumping from a Grafana alert/spike → Prometheus metrics → JSON logs filtered by `request_id` → Langfuse trace to pinpoint root cause in `< 3 minutes`.
- **Blameless Postmortem Structure:** Summary, User Impact, Timeline (UTC), Root Cause (5 Whys), What Went Well / Poorly, and Concrete Action Items (prevent recurrence, not blame people).

### Where to Learn
- Google SRE Book (Free) — [Postmortem Culture: Learning from Failure](https://sre.google/sre-book/postmortem-culture/) & [Example Postmortem](https://sre.google/sre-book/example-postmortem/)
- [Principles of Chaos Engineering](https://principlesofchaos.org/) *(~10 min)*

---

## Week 8: AI System Design, Inference Trade-offs, ADRs & FinOps

### What Specifically to Learn
- **Classic Distributed Design:** Distributed Rate Limiter, Large-Scale Async Job Queue, Notification/Webhook delivery (retries, backoff, dead-lettering), DB Read Replicas & Partitioning for 10x scale.
- **LLM Inference Internals (TA-level):** Prefill (compute-bound, drives **TTFT**) vs Decode (memory-bandwidth-bound, drives **TPOT**), **KV-Cache** memory growth, Continuous Batching (`vLLM`), and break-even math for **Self-Hosted GPU vs Managed API**.
- **Architecture Decision Records (ADRs):** Context → Decision → Alternatives Considered → Trade-offs / Consequences.
- **AI FinOps Unit Economics:** Calculating total cost per 1M requests (input/output tokens + cache hit rate + tiered routing ratio + compute/DB infra).

### Where to Learn
- *Designing Data-Intensive Applications* (Martin Kleppmann) — **Selected Chapters only:** Ch. 1 (Reliability & Scalability), Ch. 3 (Storage & Retrieval), Ch. 5 (Replication), Ch. 7 (Transactions).
- ByteByteGo Blog — [System Design Articles](https://blog.bytebytego.com/) *(or Alex Xu's System Design Interview Vol. 1: Rate Limiter & Message Queue chapters)*.
- Anyscale Blog — [How Continuous Batching Enables 23x Throughput in LLM Inference](https://www.anyscale.com/blog/continuous-batching-llm-inference) *(best intro to Prefill/Decode, KV-Cache, vLLM)*.
- [ADR GitHub Organization](https://adr.github.io/) *(lightweight MADR / Nygard templates)*.
