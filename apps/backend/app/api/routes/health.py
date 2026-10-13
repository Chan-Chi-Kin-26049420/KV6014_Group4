from fastapi import APIRouter, HTTPException, Request
from psycopg import OperationalError
from psycopg_pool import AsyncConnectionPool, PoolTimeout

router = APIRouter(
    prefix = "/health",
    tags = ["Health"]
)

@router.get("")
async def health():
    return {"status": "ok"}

@router.get("/database")
async def database_health(request: Request):
    
    pool: AsyncConnectionPool = request.app.state.db_pool

    try:
        
        async with pool.connection() as connection:
            await connection.execute("SELECT 1")
            
    except (OperationalError, PoolTimeout) as error:
        
        raise HTTPException(
            status_code = 503,
            detail = "Database unavailable",
        ) from error

    return {"database": "ok"}
