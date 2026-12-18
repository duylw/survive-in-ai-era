# Practical SOLID & Design Patterns for the AI Platform / TA Roadmap

> **Fast-Learning Rule (AI Era):** You do **not** need to memorize all 23 textbook GoF patterns. This guide distills only the **5 SOLID principles** and **10 battle-tested patterns** used daily in Backend Systems & AI Platforms — enough to design clean architectures, **critically review AI-generated code** (AI loves creating God-functions and tight coupling), and apply directly to [RoadMap_FastTrack.md](./RoadMap_FastTrack.md).

---

## 1. SOLID — Practical Application to the 8-Week Project

### S — Single Responsibility Principle (SRP)
* **Core Idea:** A class or module should have only **one reason to change**.
* **Common Pitfall (especially in AI-generated code):** Cramming HTTP parsing, SQL queries, OpenAI calls, JSON parsing, and logging into a single FastAPI route handler.
* **How to Apply (Weeks 1–2):**
  * Split the codebase cleanly from Day 1 into 4 layers:
    1. `api/` (FastAPI routes): HTTP request parsing, Pydantic validation, status codes only.
    2. `services/`: business logic (job creation, idempotency checks, orchestration).
    3. `repositories/`: PostgreSQL / Redis data access only (where Week 2 SQL optimizations live).
    4. `workers/`: queue consumers executing heavy/LLM tasks.

### O — Open/Closed Principle (OCP)
* **Core Idea:** Open for extension, closed for modification — add new behavior by **adding new code** rather than hacking existing working code.
* **How to Apply (Weeks 3–4):**
  * **Week 3 (LLM Gateway):** Adding a new provider (OpenAI → Gemini → Claude → local vLLM) means adding a new class implementing a shared interface, rather than growing a giant `if provider == "openai": ... elif provider == "gemini": ...` chain.
  * **Week 4 (Eval Harness):** Adding a new scoring metric (`ExactMatch`, `JsonSchemaCheck`, `LLMJudge`) means adding a new Evaluator class and registering it.

### L — Liskov Substitution Principle (LSP)
* **Core Idea:** Any subtype/implementation must be swappable for its base interface **without breaking the caller or requiring type-checking `if/else` hacks**.
* **How to Apply (Week 3):**
  * When implementing **Fallback** across LLM providers (`OpenAIProvider`, `GeminiProvider`, `MockProvider`), every provider must return the **exact same normalized type** (e.g., `LLMResponse(text, input_tokens, output_tokens, latency_ms)`) and raise the **same internal exceptions** (`RateLimitError`, `ProviderTimeoutError`) instead of leaking vendor-specific SDK exceptions.

### I — Interface Segregation Principle (ISP)
* **Core Idea:** Keep interfaces small and focused; don't force a class to implement methods it doesn't use. In Python, use `typing.Protocol`.
* **How to Apply (Week 3):**
  * Instead of one bloated `AIService` interface with `generate()`, `embed()`, `stream()`, and `count_tokens()`, split into focused `Protocol`s (`TextGenerator`, `Embedder`). A deterministic regex/hybrid handler only needs to implement `TextGenerator`.

### D — Dependency Inversion Principle (DIP) *(Most Important)*
* **Core Idea:** High-level business logic should depend on **abstractions (`Protocol`/`ABC`)**, never directly on concrete implementations (Postgres, OpenAI SDK).
* **How to Apply (Weeks 1–4):**
  * Leverage **FastAPI Dependency Injection (`Depends`)**. `JobService` receives `repo: JobRepository` and `llm: LLMClient` (as `Protocol`s) via constructor injection.
  * **Huge Payoff:** In Weeks 1–4, you can run unit tests and pipeline tests using `InMemoryJobRepo` and `FakeLLMClient` in **milliseconds** — without spinning up Postgres or spending `$0.01` on LLM APIs.

---

## 2. Group A: 6 Essential Code-Level Patterns (Clean, Extensible Python)

### 1. Repository Pattern
* **What it is:** An abstraction layer isolating DB queries (`asyncpg`/SQLAlchemy) from business logic.
* **Roadmap Application (Weeks 1–2):**
  * All queries on `jobs`, `job_logs`, and `results` live inside `JobRepository`.
  * When you run `EXPLAIN ANALYZE` in Week 2 and rewrite slow queries or switch to raw SQL, you **only touch the Repository** — zero changes to Services or API routes.

### 2. Adapter Pattern
* **What it is:** A wrapper that translates incompatible third-party SDK interfaces into your own unified internal interface.
* **Roadmap Application (Week 3):**
  * Every LLM vendor has a different SDK, message format, and token counting structure (`openai`, `google-genai`, `anthropic`). Build `OpenAIAdapter` and `GeminiAdapter` conforming to a single internal `LLMProvider` Protocol.

### 3. Strategy Pattern
* **What it is:** Encapsulating interchangeable algorithms into separate classes so they can be **swapped dynamically at runtime**.
* **Roadmap Application (Weeks 3–4):**
  * **Tiered Model Routing (Week 3):** Encapsulate routing policies (`CostOptimizedRouter`, `LatencyOptimizedRouter`, `ComplexityBasedRouter`) for clean A/B benchmarking.
  * **Eval Scorers (Week 4):** Each evaluation method (`ExactMatchStrategy`, `LLMJudgeStrategy`) is a Strategy plugged into the Eval Harness.

### 4. Decorator Pattern (or Middleware)
* **What it is:** Wrapping an object in independent layers of behavior without modifying its core implementation.
* **Roadmap Application (Weeks 3–4):**
  * The **cleanest way to build an LLM Gateway**. Instead of a 300-line `call_llm()` function, stack composable layers:
    ```text
    TracingDecorator (Langfuse/OTel)
      └── CostTrackingDecorator (Token counting & budgets)
            └── CacheDecorator (Redis Cache)
                  └── ResilienceDecorator (Retry + Circuit Breaker + Fallback)
                        └── BaseLLMProvider (Actual vendor API call)
    ```
  * Makes toggling Cache or Tracing a 1-line config change during benchmarks or Week 7 Chaos Testing.

### 5. Chain of Responsibility Pattern
* **What it is:** Passing a request through a sequential pipeline of handlers where each step can inspect, transform, or **reject** the request.
* **Roadmap Application (Week 3):**
  * Build the **Guardrails** pipeline for Input/Output:
    `MaxLengthCheck` → `PIIRedactionFilter` (mask emails/phones) → `PromptInjectionCheck` → `LLM Call` → `PydanticSchemaValidator`.
  * Adding a new safety check simply means inserting one new link into the chain.

### 6. Factory Pattern
* **What it is:** Centralizing complex object creation in one place based on config or environment variables.
* **Roadmap Application (Weeks 3 & 5):**
  * Read environment variables (`LLM_PROVIDER`, `ENABLE_CACHE`, `ENV=local|prod`) to assemble the exact Decorator + Provider stack while keeping `main.py` and `worker.py` clean.

---

## 3. Group B: 4 Distributed & Cloud Resilience Patterns (Platform / TA Mindset)

> This is the group that separates **coders** from **Systems / Platform Engineers & TAs** — AI can write syntax, but **you** decide which resilience patterns keep production alive.

### 7. Queue-Based Load Leveling & Dead Letter Queue (DLQ)
* **What it is:** Using a queue (Redis) as a shock absorber between fast HTTP ingestion and slow, flaky LLM workers. Jobs that exceed max retries move to a **DLQ** for inspection instead of poisoning the main queue.
* **Roadmap Application (Weeks 1–2):**
  * The API responds `202 Accepted` + `job_id` in `< 50ms` rather than blocking HTTP connections for 10–20s waiting on LLMs (preventing Load Balancer / Cloud Run timeouts).
  * Absorbs traffic spikes cleanly during Week 2 `k6` load testing.

### 8. Circuit Breaker + Retry with Exponential Backoff (& Jitter)
* **What it is:**
  * **Exponential Backoff + Jitter:** On transient errors/`429`, wait exponentially longer (`1s → 2s → 4s` + random jitter) to prevent hundreds of workers from retrying in lockstep (*Thundering Herd*).
  * **Circuit Breaker:** If the primary provider fails continuously (e.g., >50% error rate over 30s), **trip the circuit** and route immediately to the Fallback instead of hammering a dead endpoint. Periodically probe recovery (*Half-Open*).
* **Roadmap Application (Weeks 3 & 7):**
  * Implemented inside `ResilienceDecorator` in Week 3 and battle-tested under simulated `429/500` outages during **Week 7 Chaos Testing**.

### 9. Idempotency Pattern
* **What it is:** Ensuring that sending the exact same request 1 time or 5 times (network glitches, client retries, duplicate webhooks) produces **one single effect** — no duplicate DB rows and no double-charged LLM calls.
* **Roadmap Application (Week 1):**
  * Clients pass an `Idempotency-Key` header. The API checks Redis/Postgres; if the key exists, return the existing `job_id` instead of enqueueing a duplicate job.

### 10. Cache-Aside & Hybrid Routing Pattern
* **What it is:** Check Redis cache or cheap deterministic rules (regex/heuristics) first. On a *Cache Hit*, return immediately; on a *Cache Miss*, call the DB/LLM and populate the cache for future requests.
* **Roadmap Application (Weeks 2–3 & 8):**
  * Your primary lever for hitting the **≥ 30% cost/latency reduction** checkpoint in Week 4, and the core data point for your **AI FinOps (Unit Economics)** sheet in the Week 8 ADR.

---

## 4. Quick Reference by Roadmap Phase

| Phase | Core SOLID | Patterns Applied Directly | Project Location |
| :--- | :--- | :--- | :--- |
| **Weeks 1–2** (Async Backend & Hardening) | **SRP**, **DIP** | Repository, Idempotency, Queue-Based Load Leveling + DLQ, Rate Limiting | `api/`, `services/`, `repositories/`, `workers/` |
| **Week 3** (AI Gateway) | **OCP**, **LSP**, **ISP** | Adapter, Decorator, Strategy, Chain of Responsibility, Factory, Circuit Breaker + Backoff | `gateway/providers/`, `gateway/guardrails/`, `gateway/router.py` |
| **Week 4** (Eval & CI/CD) | **OCP**, **DIP** | Strategy (Eval Scorers), Fake/Mock Injection (DIP) | `evals/scorers/`, `tests/` |
| **Week 6** (AI Chaos & ADR) | All | Prove Circuit Breaker, DLQ, and Cache-Aside effectiveness with real metrics | `docs/postmortems/`, `docs/adr/` |

---

## 5. Anti-Over-Engineering Rules (For Interns & Future TAs)
1. **Rule of Three:** If you only have 1 LLM provider or 1 cache backend today, **do not build 5 layers of Abstract Factories**. Start with a clean `Protocol` (DIP) for testability; introduce full Strategy/Factory abstractions when the 2nd–3rd real implementation arrives.
2. **Stay Pythonic:** Don't drag heavy Java-style inheritance trees into Python. Favor `typing.Protocol`, `dataclass` / `Pydantic`, and lightweight functions/decorators.
3. **Use This as an AI Code-Review Checklist:** Every time AI generates a module for your project, ask 3 quick questions:
   * *Is this function doing too many things at once (SRP)?*
   * *Are external SDKs/DBs hardcoded inside business logic, making unit testing painful (DIP)?*
   * *If the external provider goes down or the client retries twice, will this survive (Resilience & Idempotency)?*
