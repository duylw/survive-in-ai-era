from fastapi import APIRouter, Request, Response, status

router = APIRouter(tags=["health"])


@router.get("/healthz", status_code=status.HTTP_200_OK)
async def liveness() -> dict[str, str]:
    """Liveness probe verifying the event loop is responsive."""
    return {"status": "ok"}


@router.get("/readyz")
async def readiness(request: Request, response: Response) -> dict[str, str]:
    """Readiness probe verifying PostgreSQL and Redis connectivity."""
    db_ok = False
    redis_ok = False

    db_pool = getattr(request.app.state, "db_pool", None)
    if db_pool is not None:
        try:
            async with db_pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
            db_ok = True
        except Exception:
            db_ok = False

    arq_pool = getattr(request.app.state, "arq_pool", None)
    if arq_pool is not None:
        try:
            redis_ok = bool(await arq_pool.ping())
        except Exception:
            redis_ok = False

    if not (db_ok and redis_ok):
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "status": "not_ready",
            "postgres": "ok" if db_ok else "error",
            "redis": "ok" if redis_ok else "error",
        }

    return {"status": "ready", "postgres": "ok", "redis": "ok"}
