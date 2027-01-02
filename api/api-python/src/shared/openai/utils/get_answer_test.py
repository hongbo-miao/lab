import asyncio
from unittest.mock import MagicMock

from agent.utils.chat_agent import chat_agent
from pydantic_ai.messages import ModelMessage, ModelResponse
from pydantic_ai.models.function import AgentInfo, FunctionModel
from shared.openai.utils.get_answer import get_answer


class TestGetAnswer:
    def test_hides_the_error_text(self) -> None:
        def fail(_: list[ModelMessage], __: AgentInfo) -> ModelResponse:
            message = "secret detail"
            raise RuntimeError(message)

        with chat_agent.override(model=FunctionModel(fail)):
            response = asyncio.run(
                get_answer(MagicMock(), None, MagicMock(), "Hi", None),
            )

        assert "Please try again" in response.answer
        assert "secret detail" not in response.answer
