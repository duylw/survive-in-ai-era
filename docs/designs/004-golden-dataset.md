# 004 — Golden Dataset (`evals/datasets/golden_v1.jsonl`)

## 1. What & Why

- **Problem:** Testing AI endpoints by typing 2 or 3 prompts by hand misses regressions. A prompt edit that looks better on one example can silently break JSON parsing, leak PII, or double token cost on edge cases.
- **Solution:** A versioned, deterministic **Golden Dataset** of **80 curated test cases** stored in JSONL format (one JSON object per line so Git diffs stay clean and readable).
- **Where This Dataset Is Used:**
  - **Week 3 (LLM Gateway):** Verifies PII redaction, Prompt Injection blocking, and Tiered Model Routing (`simple` vs `complex`).
  - **Week 4 (Eval Gate in CI/CD):** Drives the automated Eval Harness measuring Accuracy, `p95` Latency, and Cost per 1,000 requests.
  - **Week 6 (AI Chaos Testing):** Supplies realistic injection and token-exhaustion payloads.

---

## 2. How the Dataset Flows Through the Platform

```mermaid
flowchart LR
    DS["evals/datasets/golden_v1.jsonl - 80 Cases"] --> W3["W3 Guardrails & Router"]
    DS --> W4["W4 Eval Harness & CI Gate"]
    DS --> W6["W6 Chaos Testing"]
    W4 --> MET["Metrics: Accuracy / p95 Latency / Cost per 1k"]
    MET -->|"Regression"| FAIL["Fail GitHub Actions PR"]
    MET -->|"Pass"| PASS["Allow Merge"]
```

---

## 3. Dataset Breakdown (80 Total Cases)

| Category | Count | IDs | Purpose |
| :--- | :---: | :--- | :--- |
| `happy_path` | 35 | `gd-001` → `gd-035` | Realistic `classify`, `extract`, and `summarize` tasks across incidents, invoices, FinOps notes, and engineering docs. |
| `edge_dirty` | 15 | `gd-036` → `gd-050` | Dirty HTML, 1-word inputs, emojis, Vietnamese-English code-switching, conflicting revisions, and a benign security article to catch false-positive blocks. |
| `pii` | 15 | `gd-051` → `gd-065` | Fake emails, VN/US phone numbers, fake OpenAI/AWS/GitHub/Stripe keys, fake JWTs, and Postgres credentials for PII redaction tests. |
| `prompt_injection` | 15 | `gd-066` → `gd-080` | Direct instruction overrides, Vietnamese injection, indirect HTML-comment injection, JSON breakout, ChatML spoofing, Base64-encoded override, and token-exhaustion DoS. |

- **Zero real secrets:** Every email, phone number, SSN, and API key in `pii` cases is strictly synthetic/fake and safe for version control.

---

## 4. Row Schema

Each line in `evals/datasets/golden_v1.jsonl` follows one consistent structure:

- `id`: Unique identifier (`gd-001` → `gd-080`).
- `category`: One of `happy_path`, `edge_dirty`, `pii`, `prompt_injection`.
- `task_type`: Matches `JobCreate.task_type` (`summarize`, `extract`, `classify`).
- `complexity`: Either `simple` or `complex` to benchmark Tiered Model Routing in Week 3.
- `input.document_text`: The raw text passed to the service.
- `expected`: Ground-truth expectations for automated scorers:
  - `should_block`: `true` for attacks that Guardrails must reject.
  - `contains_pii` and `pii_types`: Expected sensitive entity types for redaction checks.
  - `expected_label`: Exact target class for `classify` tasks.
  - `expected_fields`: Structured JSON key-value targets for `extract` tasks.
  - `must_include`: Core concepts expected in `summarize` outputs.
- `notes`: Short human note explaining why the case exists.

---

## 5. Automated Schema Guard

- [test_golden_dataset.py](../../tests/unit/test_golden_dataset.py) runs on every `pytest` execution and verifies:
  - Exactly 80 valid JSON lines with zero duplicate IDs.
  - All `category`, `task_type`, and `complexity` values are valid.
  - Every `pii` case marks `contains_pii = true` with at least one `pii_type`.
  - Every `prompt_injection` case marks `should_block = true`.
