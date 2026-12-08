# 🦖 TARoadmap: How Not to Get Replaced by an LLM (Yet)

> *"AI won't take your job. A developer who actually understands why the database connection pool just died at 3 AM while using AI to write the boilerplate will."*

Welcome to my **8-week survival bunker** — an accelerated, no-fluff engineering roadmap to evolve from **AI Engineer Intern** → **Systems / DevOps** → **AI Platform** → **AI Technical Architect (TA)** before AI agents learn how to attend 2-hour architecture review meetings and take the blame for a production outage.

---

## 🎯 Why This Repo Exists

Right now, AI can scaffold a FastAPI app, write a `Dockerfile`, and spit out 200 lines of Terraform in 12 seconds. Great! That means typing boilerplate is no longer a moat.

What *is* still stubbornly human (and well-paid)?
- Keeping distributed systems alive when traffic spikes 10x or an LLM provider returns `429 Too Many Requests` for an hour.
- Knowing why a PostgreSQL query takes 4 seconds and fixing it down to `< 50ms`.
- Controlling AI FinOps so a buggy retry loop doesn't burn the monthly cloud budget before lunch.
- Designing architectures, defending trade-offs (ADRs), and writing blameless postmortems when things inevitably catch fire.

**The 20/80 Rule of this repo:** Let AI generate the boring 20% (scaffolding & syntax). Spend 80% of my human brain cells reviewing, breaking (Chaos Testing), benchmarking, and architecting.

---

## 🗺️ Survival Kit (Docs)

| Document | What's Inside |
| :--- | :--- |
| **[RoadMap_FastTrack.md](./docs/RoadMap_FastTrack.md)** | The main **8-week Fast-Track plan** (Python, PostgreSQL, Redis, LLM Gateway, Tracing, Eval CI/CD, Terraform on AWS, Local K8s, Chaos Testing & ADR). |
| **[STUDY_GUIDE.md](./docs/STUDY_GUIDE.md)** | Week-by-week **exact topics & curated resources** (what specifically to study and where to read it in 1.5–2h/evening). |
| **[PROJECT_STRUCTURE.md](./docs/PROJECT_STRUCTURE.md)** | Target folder structure of the completed repo, dependency rules, and when each folder is introduced (`W1`–`W8`). |
| **[SOLID_and_Patterns.md](./docs/SOLID_and_Patterns.md)** | Only the **SOLID principles & 10 Patterns** that actually matter for Backend/AI Platform (and for catching bad AI-generated code). |
| **[Git_GitHub_BestPractices.md](./docs/Git_GitHub_BestPractices.md)** | How to use SSH, Git, PRs, and Secret Hygiene without accidentally leaking an OpenAI/AWS key or nuking `main`. |
| **[RoadMap.md](./docs/RoadMap.md)** | The original 4-month blueprint (archived here for reference before we hit the turbo button). |

---

## 🛠️ Tech Stack & Survival Gear

- **Backend:** Python, FastAPI (`asyncio`), Pydantic, PostgreSQL (`asyncpg`), Redis (`ARQ` / `Celery`)
- **AI Platform:** Custom LLM Gateway (Tiered Routing, Caching, PII Guardrails, Circuit Breaker), Eval Harness, Langfuse / OpenTelemetry
- **Infra & Observability:** Docker, GitHub Actions (with Eval Gate), Prometheus + Grafana, Terraform (AWS), Kubernetes (`kind`/`k3s`), plus architectural mapping to GCP Cloud Run
- **Cloud Budget:** `$80` AWS Credit + `$0` Local K8s + strict `terraform destroy` discipline (because surprise cloud bills are scarier than AGI).

---

*Status: Currently upgrading from "prompt wrapper" to "the person who gets paged when the prompt wrapper melts down."* 🚀
