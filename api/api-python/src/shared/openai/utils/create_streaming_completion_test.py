import asyncio
from unittest.mock import AsyncMock, MagicMock

from agent.utils.chat_agent import chat_agent
from pydantic_ai.models.test import TestModel
from shared.openai.types.chat_completion_request import ChatCompletionRequest
from shared.openai.types.chat_message import ChatMessage
from shared.openai.types.role import Role
from shared.openai.utils.create_streaming_completion import create_streaming_completion


class TestCreateStreamingCompletion:
    def test_saves_the_conversation(self) -> None:
        memory_client = AsyncMock()
        memory_client.search.return_value = {"results": []}
        request = ChatCompletionRequest(
            model="test",
            messages=[ChatMessage(role=Role.USER, content="Hi")],
            user_id="user-1",
        )

        async def collect_events() -> list[str]:
            events = create_streaming_completion(
                memory_client,
                request,
                "Hi",
                None,
                MagicMock(),
            )
            return [event async for event in events]

        model = TestModel(call_tools=[], custom_output_args={"answer": "Hello"})
        with chat_agent.override(model=model):
            events = asyncio.run(collect_events())

        assert events[-1] == "data: [DONE]\n\n"
        memory_client.add.assert_awaited_once()
