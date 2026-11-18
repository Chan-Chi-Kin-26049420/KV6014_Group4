from collections.abc import AsyncIterator

from fastapi import Request

from app.integrations.qwen import QwenClient

async def get_qwen_client(request: Request) -> AsyncIterator[QwenClient]:

    client: QwenClient = request.app.state.qwen_client

    async with client.admission_limit:

        yield client
