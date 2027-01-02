import asyncio
from unittest.mock import MagicMock

from agent.utils.chat_agent import chat_agent
from pydantic_ai.models.test import TestModel
from shared.openai.types.chat_completion_request import ChatCompletionRequest
from shared.openai.types.chat_message import ChatMessage
from shared.openai.types.role import Role
from shared.openai.utils.stream_answer import stream_answer


class TestStreamAnswer:
    def test_streams_the_whole_answer(self) -> None:
        async def collect_answer() -> str:
            deltas = stream_answer(
                memory_client=MagicMock(),
                document_context=None,
                httpx_client=MagicMock(),
                request=ChatCompletionRequest(
                    model="test",
                    messages=[ChatMessage(role=Role.USER, content="Hi")],
                ),
                question="Hi",
            )
            return "".join([delta async for delta in deltas])

        model = TestModel(call_tools=[], custom_output_args={"answer": "Hello there"})
        with chat_agent.override(model=model):
            assert asyncio.run(collect_answer()) == "Hello there"
