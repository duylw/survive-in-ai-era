# 4-Month Roadmap (Original Archive): From AI Engineer Intern to Systems / Platform / TA

> *Note: This is the original 16-week blueprint archived for reference. For the active, accelerated 8-week plan, see [RoadMap_FastTrack.md](./RoadMap_FastTrack.md).*

## 1. Overview & Execution Principles
* **Goal:** Break out of the "LLM wrapper" zone and build a solid foundation in Backend Systems, Production AI, DevOps/Observability, Infrastructure as Code (IaC), and System Design.
* **Target Time Budget:** ~20 hours/week (sustainable pace to avoid burnout).
  * **Mon – Thu (2 hrs/evening = 8 hrs):** Core theory, reading docs, small labs, GCP ACE prep.
  * **Fri:** Rest or review infrastructure/engineering issues encountered at work during the week.
  * **Sat (6 hrs):** Deep work — build core features for the monthly project.
  * **Sun (6 hrs):** Write tests, load test, deploy, measure Checkpoint metrics, and write documentation.
* **Cloud Strategy:**
  * **AWS (`$80` over 3 months):** Hands-on building, breaking, and optimizing real infrastructure. **Mandatory:** Create **AWS Budgets Alerts on Day 1** at `$10`, `$30`, `$60`. Always stop resources or run `terraform destroy` when idle.
  * **GCP (Always Free + Workplace Environment):** Observe real systems at work (request `Viewer` access on dev/staging if possible), use GCP Always Free (`e2-micro`, Cloud Run, Cloud Build) in Month 4, and study for **Associate Cloud Engineer (ACE)**.

---

## 2. Month 1: Backend Systems & Database (Building the System Backbone)

* **Focus:** Asynchronous processing, queues, PostgreSQL optimization, caching, and Linux/EC2 fundamentals.
* **Project:** **Async Document/Data Processing Service** — An API that ingests data, immediately returns a `job_id`, offloads LLM calls to background workers, persists results to PostgreSQL, retries on failure, and notifies completion via webhook.
* **Estimated AWS Budget:** `~$5` (spin up EC2 at the end of the month for v1 deployment).

### Weekly Plan
* **Week 1: API Design & Async Processing**
  * [ ] Review Event Loop mechanics, I/O-bound vs. CPU-bound workloads (FastAPI/Python or Go/Node depending on primary stack).
  * [ ] Design clean REST APIs: proper status codes, validation (Pydantic), centralized error handling, and **Idempotency** (prevent duplicate jobs on client retry).
  * [ ] Initialize the project repo and local environment via Docker Compose (App + PostgreSQL + Redis).
* **Week 2: PostgreSQL & Query Optimization**
  * [ ] Design job schema (`jobs`, `job_logs`, `results`); understand Foreign Keys, Normalization vs. Denormalization.
  * [ ] Learn B-Tree Indexes, Composite Indexes, Transaction Isolation Levels, and Connection Pooling.
  * [ ] Seed 500,000 synthetic rows and use `EXPLAIN ANALYZE` to find and optimize 3 slow queries.
* **Week 3: Redis, Queue & Worker Reliability**
  * [ ] Integrate a task queue (Celery / BullMQ / Redis Streams) to decouple LLM calls from the HTTP request path.
  * [ ] Implement Retry with Exponential Backoff and a Dead Letter Queue (DLQ) for repeatedly failing jobs.
  * [ ] Add basic Redis-backed Rate Limiting to protect the API.
* **Week 4: Load Testing & AWS v1 Deployment**
  * [ ] Write `k6` or `Locust` load test scripts simulating 50–100 concurrent users.
  * [ ] Provision an AWS EC2 `t3.small`, configure SSH keys and Security Groups, install Docker, and deploy v1.
  * [ ] Document bottlenecks discovered under load and shut down EC2 afterward.

### Month 1 Checkpoint
* [ ] System handles 50–100 concurrent requests without timeouts or exhausting DB connections.
* [ ] 3 queries on the 500,000-row table run under `50ms` after indexing.
* [ ] Can clearly explain the full flow of a request: `Client → API → Queue → Worker → DB`.

---

## 3. Month 2: Production AI, Docker, CI/CD & Observability

* **Focus:** Controlling LLM accuracy/cost, production-grade Docker packaging, automated deployment, and observability.
* **Project:** **Mini LLM Gateway & Eval Harness + Grafana Stack** — Wrap Month 1 with a Gateway managing tokens/caching/fallbacks, an automated Eval suite, CI/CD, and monitoring dashboards.
* **Estimated AWS Budget:** `~$25` (EC2 + S3 for logs/datasets).
* **GCP ACE (2 hrs/week):** Review Google Cloud Resource Hierarchy (Org/Folder/Project), Billing, and IAM basics.

### Weekly Plan
* **Week 5: LLM Reliability & Cost Control**
  * [ ] Enforce Structured Outputs (strict JSON schema) and implement input/output Guardrails.
  * [ ] Build an **LLM Gateway** supporting automated token/cost accounting, **Fallback** (auto-switch to backup model on error/rate-limit), and **Circuit Breaker**.
  * [ ] Apply Hybrid logic (regex/deterministic rules or Redis caching) for cases that don't require an LLM.
* **Week 6: Automated Evaluation (Eval Harness)**
  * [ ] Create a **Golden Dataset** (50–100 realistic test cases including edge cases and dirty inputs).
  * [ ] Write an automated Eval script (exact match + LLM-as-a-Judge) measuring **Accuracy**, **Latency (p50/p95)**, and **Cost per 1,000 requests**.
  * [ ] Store Eval runs and datasets on AWS S3.
* **Week 7: Linux, Production Docker & CI/CD**
  * [ ] Optimize `Dockerfile` with Multi-stage builds, non-root user, and `HEALTHCHECK`.
  * [ ] Configure Nginx or Caddy as a Reverse Proxy with HTTPS (Let's Encrypt) on AWS EC2.
  * [ ] Build **GitHub Actions**: on push to `main`, run unit tests → run lightweight Eval → build Docker image → deploy to EC2.
* **Week 8: Observability (Logging & Monitoring)**
  * [ ] Switch all logs to Structured Logging (JSON) tagged with `request_id`/`job_id`.
  * [ ] Deploy **Prometheus + Grafana** to track RPS, error rate (4xx/5xx), p95 latency, CPU/RAM, and daily token cost.
  * [ ] Run light Chaos Testing: kill the DB or block outbound LLM API traffic and practice debugging via Grafana + logs.

### Month 2 Checkpoint
* [ ] Automated quantitative report comparing Accuracy / Latency / Cost across 2 prompt versions or models.
* [ ] Proven **≥ 30%** token cost or latency reduction via caching or hybrid processing.
* [ ] Wipe all server containers and rebuild the entire system via CI/CD in **< 10 minutes**.
* [ ] Identify root cause of simulated incidents via Grafana + logs in **< 3 minutes**.

---

## 4. Month 3: Cloud Infra, Terraform (IaC) & Kubernetes

* **Focus:** Infrastructure as Code (IaC), Cloud Networking (VPC), Kubernetes internals, and accelerated GCP ACE practice.
* **Project:** **Infrastructure as Code on AWS & Local K8s Cluster** — Provision the full AWS stack with Terraform (VPC, Subnets, EC2, RDS, ALB, Security Groups) and run the app on local Kubernetes (`kind` or `k3s`).
* **Estimated AWS Budget:** `~$40–50` (use remaining credit before Month 3 expiration).
* **GCP ACE (4–5 hrs/week):** Practice `gcloud` CLI, IAM roles, VPC/Firewall rules, Compute Engine, Cloud SQL, and GKE.

### Weekly Plan
* **Week 9: Cloud Networking & Terraform Basics**
  * [ ] Learn Cloud Networking: VPC, Public/Private Subnets, Route Tables, Internet Gateway, NAT Gateway, Security Groups.
  * [ ] Learn Terraform syntax: Providers, Resources, Variables, Outputs, and Remote State on S3.
  * [ ] Write your first Terraform module creating a VPC + Subnet + EC2 instance.
* **Week 10: Full-Stack Terraform Provisioning**
  * [ ] Expand Terraform to create **AWS RDS (PostgreSQL)** in a Private Subnet, **Application Load Balancer (ALB)**, App EC2, and an S3 bucket.
  * [ ] Practice the full lifecycle: `terraform plan` → `terraform apply` → verify live system → `terraform destroy` cleanly.
* **Week 11: Kubernetes Fundamentals**
  * [ ] Learn K8s architecture: Control Plane (API Server, Scheduler, etcd) and Worker Node (Kubelet, Container Runtime).
  * [ ] Set up a free local K8s cluster using `kind` or `k3s`.
  * [ ] Write YAML manifests (`Deployment`, `Service`, `ConfigMap`, `Secret`, `Ingress`) to run API + Worker + Redis locally.
* **Week 12: Auto-Scaling & Mapping to GCP**
  * [ ] Configure `HorizontalPodAutoscaler (HPA)` and `Resource Requests/Limits` on local K8s, then load test with `k6` to observe Pod autoscaling.
  * [ ] Clean up all AWS resources before the `$80` credit expires.
  * [ ] Map Month 3 concepts to GCP: EC2 ↔ Compute Engine, RDS ↔ Cloud SQL, ALB ↔ Cloud Load Balancing, EKS ↔ GKE.

### Month 3 Checkpoint
* [ ] `terraform apply` provisions the full Public/Private stack cleanly and `terraform destroy` leaves zero orphaned resources.
* [ ] App runs stably on local K8s and autoscales Pods under load.
* [ ] Comfortable with core `kubectl` and `gcloud` commands and GCP IAM fundamentals.

---

## 5. Month 4: System Design, GCP Capstone & ACE Exam

* **Focus:** System architecture mindset (stepping stone to TA), live deployment on GCP Always Free, and completing GCP ACE.
* **Project:** **GCP Cloud Run Deployment & System Design Document (ADR)** — Deploy a slim version to GCP Cloud Run via Terraform and author a System Design & ADR analyzing a 10x traffic scale-up.
* **Cloud Budget:** `$0` (**GCP Always Free Tier**: Cloud Run, Cloud Build, Artifact Registry).

### Weekly Plan
* **Week 13: Deploying on GCP Always Free Tier**
  * [ ] Push the LLM Gateway Docker image to **GCP Artifact Registry**.
  * [ ] Write GCP Terraform to deploy the service on **Cloud Run** (serverless container, scales to zero when idle).
  * [ ] Inspect logs and metrics in **Cloud Logging & Cloud Monitoring**.
* **Week 14: System Design & Trade-Offs**
  * [ ] Study 4 core System Design problems: Distributed Rate Limiter, Large-Scale Async Job Queue, Notification System, and LLM Caching/Routing Architecture.
  * [ ] Practice analyzing Single Points of Failure (SPOF), bottlenecks, CAP Theorem, and cost vs. reliability trade-offs.
* **Week 15: System Design & ADR (Capstone)**
  * [ ] Author a 2–3 page **System Design & ADR (Architecture Decision Record)** for your system:
    * Current architecture diagram (Excalidraw/Mermaid).
    * Technology rationale (e.g., why use a Queue, why Cloud Run over GKE initially).
    * Detailed 10x traffic scaling plan (DB read replicas, sharding/partitioning, multi-region, LLM cost optimization).
* **Week 16: Final Review & GCP ACE Practice Exams**
  * [ ] Complete 3–4 practice exams for **Google Cloud Associate Cloud Engineer (ACE)**.
  * [ ] Analyze missed questions and review common traps (IAM least privilege, VPC peering/Shared VPC, GKE networking, Cloud Storage classes).
  * [ ] Once consistently scoring **≥ 85%**, schedule the official exam.

### Month 4 Checkpoint
* [ ] System runs smoothly on GCP Cloud Run via Terraform at `$0` cost.
* [ ] Completed System Design & ADR, able to present and defend it smoothly in 15 minutes.
* [ ] Consistently scoring ≥ 85% on GCP ACE practice exams.

---

## 6. Curated Resources
* **Backend & Database:** Official PostgreSQL documentation (`EXPLAIN`), *Designing Data-Intensive Applications* (selected chapters: 1, 3, 5, 7).
* **Load Testing:** `k6` (Grafana k6 docs).
* **Docker & K8s:** Docker Official Best Practices, Kubernetes Official Docs (Concepts), `kind` or `k3s`.
* **Terraform:** HashiCorp Learn (Terraform Tutorials for AWS & GCP).
* **System Design:** *System Design Interview – Vol 1* (Alex Xu), ByteByteGo blog.
* **GCP ACE:** Google Cloud Skills Boost (check if your company sponsors it), Official Google Cloud ACE Exam Guide, practice tests on Whizlabs or Tutorials Dojo.
