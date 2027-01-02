from fastapi import Request
from mem0 import AsyncMemory


def get_memory_client(request: Request) -> AsyncMemory:
    return request.app.state.memory_client
