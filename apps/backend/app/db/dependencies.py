from collections.abc import AsyncIterator

from asyncpg import Connection, Pool
from fastapi import Request

async def get_connection(request: Request) -> AsyncIterator[Connection]:

    pool: Pool = request.app.state.db_pool

    async with pool.acquire() as connection:
        
        yield connection