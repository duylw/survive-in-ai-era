# 005 — Production CI Pipeline & Hardened Multi-Stage Docker

## 1. What & Why

- **Problem:**
  - The Week 1 `Dockerfile` was single-stage, ran as `root`, and kept `/root/.cache/uv` inside the image layer, increasing image size and **Cold Start** latency on Cloud Run / ECS Fargate.
  - Without automated CI, lint regressions, broken unit tests, or invalid Dockerfiles can slip into `main`.
- **Goal:**
  - Harden the container image for security and fast Cold Starts.
  - Automate `ruff`, `pytest`, and Docker build verification on every PR and push via GitHub Actions.

---

## 2. CI & Multi-Stage Docker Architecture

### GitHub Actions Pipeline (`.github/workflows/ci.yml`)

```mermaid
flowchart LR
    PR["Push / Pull Request to main"] --> LINT["Job 1: lint-and-test"]
    LINT --> R1["uv sync --frozen"]
    R1 --> R2["ruff check + format"]
    R2 --> R3["pytest tests/unit -v"]
    R3 -->|"Pass"| BUILD["Job 2: docker-build"]
    BUILD --> B1["Docker Buildx multi-stage verify"]
    R3 -.->|"Week 4 addition"| EVAL["Eval Gate - golden_v1.jsonl"]
```

### Multi-Stage Docker Build (`Dockerfile`)

```mermaid
flowchart LR
    S1["Stage 1: builder - uv image"] -->|"uv sync with BuildKit cache mount"| VENV["/app/.venv"]
    VENV -->|"COPY --from=builder"| S2["Stage 2: runtime - python:3.12-slim"]
    APP["app/ source code"] -->|"COPY --chown=appuser"| S2
    S2 --> USER["USER appuser - non-root + HEALTHCHECK"]
```

---

## 3. Key Hardening Decisions

- **Two-stage separation (`builder` → `runtime`):**
  - The final image contains **no `uv` binary, no build tools, and no `/root/.cache/uv`**.
  - BuildKit `--mount=type=cache,target=/root/.cache/uv` speeds up local and CI rebuilds while keeping zero cache bytes inside the shipped image.
- **Bytecode pre-compilation (`UV_COMPILE_BYTECODE=1`):**
  - Compiles `.pyc` files at build time so Python starts faster during **Cold Start** on Cloud Run or ECS Fargate.
- **Non-root user (`appuser`):**
  - Prevents container breakout processes from running with `root` privileges.
- **Strict `.dockerignore`:**
  - Excludes `.git`, `.venv`, `docs/`, `tests/`, `evals/`, `scripts/`, and `.env*` so changing docs or tests never invalidates Docker dependency layers.
- **Shared image tag + `HEALTHCHECK` handling:**
  - Both `api` and `worker` in `docker-compose.yml` share `image: taroadmap-app:local`.
  - The image includes a built-in `HEALTHCHECK` targeting `http://127.0.0.1:8000/healthz` for `api`, while `worker` disables that HTTP check in `docker-compose.yml` because the ARQ worker does not serve HTTP.
- **Minimal CI permissions:**
  - `.github/workflows/ci.yml` sets `permissions: contents: read` following least-privilege security hygiene.

---

## 4. How to Verify Locally

1. **Build and check image size:**
   ```bash
   docker compose build
   docker images taroadmap-app:local
   ```
2. **Confirm container runs as non-root (`appuser`):**
   ```bash
   docker compose run --rm api id
   ```
   - Expected output includes `uid=... (appuser)` rather than `uid=0(root)`.
3. **Confirm container healthcheck passes:**
   ```bash
   docker compose up -d
   docker compose ps
   ```
   - Expected: `api` transitions to `(healthy)` after startup.
4. **Verify GitHub Actions:** Push to a branch or `main` and check the **Actions** tab on GitHub to confirm both `Lint & Unit Tests` and `Verify Production Docker Build` turn green.
