from fastapi import Request

from app.integrations.qwen import QwenClient

def get_qwen_client(request: Request) -> QwenClient:

    return request.app.state.qwen_client
