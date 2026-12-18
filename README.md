# 🦖 TARoadmap: How Not to Get Replaced by an LLM (Yet)

> *"AI won't take your job. An engineer who knows why the LLM endpoint just stalled at 3 AM — and uses AI to write the boilerplate — will."*

Welcome to my **6-week survival bunker** — an accelerated, no-fluff engineering roadmap tailored for an **AI Engineer Intern** evolving into **AI Platform** → **AI Technical Architect (TA)** before AI agents learn how to attend 2-hour architecture review meetings and take the blame for a production outage.

---

## 🎯 Why This Repo Exists

Right now, AI can scaffold a FastAPI app, write a `Dockerfile`, and spit out Terraform in 12 seconds. Typing boilerplate is no longer a moat.

What *is* still stubbornly human (and well-paid)?
- Keeping AI endpoints alive under burst traffic, slow streams, or when an LLM provider returns `429 Too Many Requests` for an hour.
- Measuring AI quality objectively with Eval Gates in CI/CD so prompt changes never silently break production.
- Controlling AI FinOps (caching, tiered routing, token budgets, disconnect cancellation) so a buggy retry loop doesn't burn the monthly budget before lunch.
- Designing architectures, defending trade-offs (ADRs), and writing blameless postmortems when things inevitably catch fire.

**The 20/80 Rule of this repo:** Let AI generate the boring 20% (scaffolding & syntax). Spend 80% of human brain cells designing Top-Down, reviewing, breaking (Load & Chaos Testing), and architecting.

---

## 🗺️ Survival Kit (Docs)

| Document | What's Inside |
| :--- | :--- |
| **[RoadMap_FastTrack.md](./docs/RoadMap_FastTrack.md)** | The active **6-week Fast-Track plan** (Async FastAPI/ARQ, SSE Streaming & Rate Limiting, LLM Gateway, Langfuse Tracing, Eval CI/CD, Serverless Containers, AI Chaos Testing & ADR). |
| **[STUDY_GUIDE.md](./docs/STUDY_GUIDE.md)** | Week-by-week **exact topics & curated resources** for weekday study slots. |
| **[PROJECT_STRUCTURE.md](./docs/PROJECT_STRUCTURE.md)** | Target folder structure of the completed repo, dependency rules, and when each folder is introduced (`W1`–`W6`). |
| **[SOLID_and_Patterns.md](./docs/SOLID_and_Patterns.md)** | Only the **SOLID principles & 10 Patterns** that actually matter for Backend/AI Platform (and for catching bad AI-generated code). |
| **[Git_GitHub_BestPractices.md](./docs/Git_GitHub_BestPractices.md)** | How to use SSH, Git, PRs, and Secret Hygiene without leaking an OpenAI/AWS key or nuking `main`. |

---

## 🛠️ Tech Stack & Survival Gear

- **AI Backend:** Python 3.12, FastAPI (`asyncio`, SSE Streaming), Pydantic, PostgreSQL (`asyncpg`), Redis (`ARQ`, Rate Limiting, Caching), `httpx`
- **AI Platform:** Custom LLM Gateway (Tiered Routing, Caching, PII/Injection Guardrails, Circuit Breaker, Token Budget), Eval Harness, Langfuse / OpenTelemetry
- **Infra & Delivery:** Multi-stage Docker (`uv`), GitHub Actions (with Eval Gate), `k6` Load Testing, lightweight Terraform (AWS ECS Fargate / GCP Cloud Run)
- **Cloud Budget:** Local-first (`$0`) + slim serverless deploy in Week 5 (`$5–15` AWS credit + strict `terraform destroy` discipline).

---

*Status: Currently upgrading from "prompt wrapper" to "the person who gets paged when the prompt wrapper melts down."* 🚀
