# Git & GitHub Best Practices (Production & Workplace Standard)

> A concise, principle-driven checklist for working safely with Git and GitHub — designed to keep you **accident-free at work** and keep your [RoadMap_FastTrack.md](./RoadMap_FastTrack.md) repository at production standard.

---

## 1. Authentication & Identity
* **SSH Only:** Always authenticate with GitHub over SSH (`Ed25519` key with a passphrase) rather than HTTPS + personal access tokens.
* **Separate Personal & Work Identities:** Maintain distinct SSH keys and Git emails for personal projects vs. company repositories so work commits are never authored under a personal identity (and vice versa).

---

## 2. Safe Git Defaults
* **Default branch:** Always standardize on `main`.
* **No accidental rebase on pull:** Disable automatic rebase on pull; prefer fast-forward-only pulls so divergent history is handled intentionally.
* **Auto-prune:** Automatically prune stale remote-tracking branches on fetch.
* **Line-ending consistency (Windows ↔ Linux/Docker):** Normalize line endings so committed files always use `LF`, preventing subtle breakage inside Linux containers and CI pipelines.

---

## 3. Branching, Merging & History Hygiene
* **Never push directly to `main`:** All changes must go through a dedicated branch (`feat/...`, `fix/...`, `chore/...`, `docs/...`) and land via a **Pull Request (PR)**.
* **Never rebase or force-push shared branches:** Rewriting history on `main`, `dev`, or any branch shared with teammates changes commit hashes and causes cascading conflicts.
* **Sync safely with merge:** Bring updates from `main` into your feature branch using a standard merge rather than rebasing.
* **Squash and Merge PRs:** Keep your WIP commits on feature branches, but squash-merge into `main` so every PR becomes one clean, atomic commit that is trivial to trace or revert.
* **Revert, don't reset:** To undo a commit already pushed to `main`, always create a new inverse revert commit instead of rewriting history.

---

## 4. Commit Conventions
Follow **Conventional Commits** (`<type>(<scope>): <concise summary>`) so history is scannable and automation-ready:
* `feat` — new functionality (e.g., `feat(gateway): add tiered model routing with fallback`)
* `fix` — bug fix (e.g., `fix(worker): handle SIGTERM for graceful shutdown`)
* `perf` — performance improvement (e.g., `perf(db): add composite index on jobs`)
* `refactor` — structural change without behavior change
* `ci` / `chore` / `docs` — pipeline, tooling, or documentation updates

---

## 5. Security & Secret Hygiene (Critical for AI / Cloud / DevOps)
* **Strict `.gitignore` from Commit #1:** Always exclude `.env*` (except `.env.example`), private keys (`*.pem`, `*.key`), Python virtual environments/caches, and **Terraform state/variable files (`*.tfstate*`, `.terraform/`, `*.tfvars`)** — state files often contain database passwords and cloud secrets in plaintext.
* **Provide `.env.example`:** Document required environment variable names without real values.
* **Enable GitHub Secret Scanning & Push Protection:** Block accidental pushes containing API keys (OpenAI, AWS, GCP) before they hit the remote.
* **Use GitHub Actions Secrets:** Never hardcode credentials in workflow files.
* **Incident rule (30-second response):** If a secret is ever committed, **revoke and rotate the key immediately** — deleting it in a later commit does not remove it from Git history.

---

## 6. Repo Protection & PR Discipline (Roadmap & Internship)
* **Protect `main` (Week 4 onward):** Enable Branch Protection / Rulesets requiring a PR and passing CI status checks (Unit Tests + Eval Gate) before merging.
* **Use `pre-commit` hooks:** Automatically enforce formatting/linting (`ruff`) and secret scanning before every commit.
* **Keep PRs small & focused (< 300–400 lines):** Smaller PRs get faster, higher-quality reviews from Seniors.
* **Write a 3-part PR description:**
  1. **Why:** Problem or ticket context.
  2. **What:** Brief bullet summary of changes.
  3. **How verified:** Tests run and measurable results (for AI tasks, include a short *Before vs. After* Accuracy/Latency/Token table).
* **Self-review your diff first:** Remove debug prints, dead code, and temporary files before requesting review.
