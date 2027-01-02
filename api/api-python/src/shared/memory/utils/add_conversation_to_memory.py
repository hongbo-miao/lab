from mem0 import AsyncMemory


async def add_conversation_to_memory(
    memory_client: AsyncMemory,
    user_message: str,
    assistant_message: str,
    user_id: str,
) -> None:
    messages = [
        {"role": "user", "content": user_message},
        {"role": "assistant", "content": assistant_message},
    ]
    await memory_client.add(messages, user_id=user_id)
