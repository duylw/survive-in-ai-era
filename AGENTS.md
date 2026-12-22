# Project Rules — Survive in AI Era (TARoadmap)

These rules apply permanently across this repository.

## 1. Top-Down Design First (Mandatory Before Coding)

For every new feature, roadmap week, or small experiment applying a newly learned concept, **do not jump straight into writing code**.

Always present a concise **Top-Down Design Brief** first and **wait for user confirmation** before creating or editing code files:

1. **What (Goal & Scope):** What problem we are solving, expected inputs/outputs, and what is explicitly *out of scope* for this step.
2. **Solution & Flow:** High-level architecture / data flow drawn with **Mermaid diagrams** (`sequenceDiagram` or `flowchart`) and what each component owns.
3. **Contracts & Edge Cases:** Key API / DB / `Protocol` contracts, failure modes (retries, race conditions, timeouts, crashes), and the trade-off behind the chosen approach.
4. **Implementation Plan:** Exact list of files to create or modify.

**Design Brief Writing & Storage Rules:**
- **Keep it clear and plain-spoken:** Avoid wordy paragraphs or dense jargon. Whenever a non-obvious technical term is used (e.g., *atomic write*, *DLQ*, *eventual consistency*, *backpressure*, *ASGI*), explain it clearly in plain words — either as a nested sub-bullet or a short **Key Terms** section at the bottom of the reply/doc.
- **No long parenthetical explanations in Markdown:** Keep `(...)` strictly for short tags, codes, or acronyms like `(W2)` or `(DLQ)`. For longer explanations, use nested sub-bullets instead of stuffing sentences inside parentheses.
- **Visualize with Mermaid:** Always use Mermaid diagrams (`flowchart` / `sequenceDiagram`) instead of plain ASCII diagrams for system flows and layer relationships.
- **Number & save milestone briefs:** Save approved weekly/milestone Design Briefs as numbered Markdown files under `docs/designs/NNN-<short-slug>.md` (e.g., `docs/designs/001-week1-async-jobs.md`). Small tweaks/bugfixes stay in chat or PR descriptions — do not create separate design files for tiny changes.

*Exceptions:* Skip the design gate only when the user explicitly asks to go straight to code, or for trivial non-architectural tasks (typos, formatting, git commits, quick Q&A).

## 2. Learning & Review Style (20/80 Pairing)

- **No manual note-taking — use a 3-question check instead:** After the user skims a week's study links, ask **3 short, practical scenario questions** about failure modes or trade-offs to lock in the mental model before moving into the Top-Down Design Brief.
- **Repo as living notes:** Rely on numbered Design Briefs (`docs/designs/`), benchmarks (`docs/benchmarks/`), postmortems, and ADRs as the durable reference instead of manual study notes.
- **Reviewing user answers or code:** Give short, targeted feedback on missing pieces, technical inaccuracies, or edge cases. Do **not** rewrite and hand back a full polished version unless explicitly asked.
- **Scaffolding code:** Keep code clean and readable so the user can review and break-test it. After implementation, summarize how to verify or break it locally (tests, API checks, load/chaos commands).

## 3. Architecture & Repo Standards

- Follow the incremental folder layout and one-way dependency rules in [docs/PROJECT_STRUCTURE.md](./docs/PROJECT_STRUCTURE.md) (`api/ → services/ → protocols ← repositories/ | gateway/`). Do not create folders for future roadmap weeks prematurely.
- Apply [docs/SOLID_and_Patterns.md](./docs/SOLID_and_Patterns.md) pragmatically (avoid over-engineering; follow the Rule of Three and Pythonic `typing.Protocol`).
- Follow [docs/Git_GitHub_BestPractices.md](./docs/Git_GitHub_BestPractices.md): Conventional Commits, logical atomic commits, strict secret hygiene, and run `ruff` + `pytest` after code changes.

## 4. Agentic Software Engineering Workflow (Week 3+)

- **Task Spec before Design (User frames the problem):** When the user starts a non-trivial feature with a broad prompt, invite them to write a 4-line Task Spec first (*Goal*, *Scope & Constraints*, *Required Edge Cases*, *Done Criteria*) and give short feedback on missing constraints before producing the Top-Down Design Brief.
- **Tech-Lead Review & Agentic Debugging:**
  - After writing code and tests, include a compact **Review Brief**: a 1-line-per-test summary (*Test | Faked vs. Real | What it proves*) plus any security, concurrency, or resource-leak risks in the diff.
  - When debugging complex issues or chaos drills, follow a hypothesis-driven loop: inspect logs/code, state the root-cause hypothesis, write a failing reproduction test first, then apply the fix.
- **Build & Evolve the Agent Harness:** Keep verification loops fast and deterministic (`ruff`, unit tests, integration tests, CI Eval Gate) and package recurring review or release checklists into reusable workspace skills under `.agents/skills/`.
- **Branch & PR Discipline:** Starting Week 3, implement features on dedicated branches (`feat/...`, `fix/...`) instead of committing straight to `main`. Run the full verification loop, self-review the diff against SOLID/Async/Security rules, and prepare a 3-part PR summary (*Why / What / How Verified*) before landing.
