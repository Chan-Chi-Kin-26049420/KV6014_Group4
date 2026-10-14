from fastapi import APIRouter, HTTPException, Request
import asyncpg

router = APIRouter(
    prefix = "/health",
    tags = ["Health"]
)

@router.get("")
async def health():
    return {"status": "ok"}

@router.get("/db")
async def database_health(request: Request):
    
    pool: asyncpg.Pool = request.app.state.db_pool

    try:
        
        async with pool.acquire(timeout = 5) as connection:
            await connection.fetchval("SELECT 1")

    except (asyncpg.PostgresError, OSError, TimeoutError) as error:
        raise HTTPException(
            status_code = 503,
            detail = "Database unavailable",
        ) from error

    return {"database": "ok"}
