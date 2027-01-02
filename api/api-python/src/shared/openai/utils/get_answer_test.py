import asyncio
from unittest.mock import MagicMock

from agent.types.chat_response import ChatResponse
from agent.utils.chat_agent import chat_agent
from pydantic_ai.messages import ModelMessage, ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from shared.openai.types.chat_completion_request import ChatCompletionRequest
from shared.openai.types.chat_message import ChatMessage
from shared.openai.types.role import Role
from shared.openai.utils.get_answer import get_answer


class TestGetAnswer:
    def test_hides_the_error_text(self) -> None:
        def fail(_: list[ModelMessage], __: AgentInfo) -> ModelResponse:
            message = "secret detail"
            raise RuntimeError(message)

        request = ChatCompletionRequest(
            model="test",
            messages=[ChatMessage(role=Role.USER, content="Hi")],
        )
        with chat_agent.override(model=FunctionModel(fail)):
            response = asyncio.run(
                get_answer(MagicMock(), None, MagicMock(), request, "Hi"),
            )

        assert "Please try again" in response.answer
        assert "secret detail" not in response.answer

    def test_sends_history_and_settings_to_the_model(self) -> None:
        def answer(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
            contents = [
                getattr(part, "content", None)
                for message in messages
                for part in message.parts
            ]
            assert contents == ["Be brief", "I am Ada", "Hi Ada", "Who am I?"]
            assert info.instructions is not None
            assert info.model_settings is not None
            assert info.model_settings.get("temperature") == 0.5
            assert info.model_settings.get("max_tokens") == 10
            return ModelResponse(
                parts=[ToolCallPart(info.output_tools[0].name, {"answer": "Ada"})],
            )

        request = ChatCompletionRequest(
            model="test",
            messages=[
                ChatMessage(role=Role.SYSTEM, content="Be brief"),
                ChatMessage(role=Role.USER, content="I am Ada"),
                ChatMessage(role=Role.ASSISTANT, content="Hi Ada"),
                ChatMessage(role=Role.USER, content="Who am I?"),
            ],
            temperature=0.5,
            max_tokens=10,
        )
        with chat_agent.override(model=FunctionModel(answer)):
            response = asyncio.run(
                get_answer(MagicMock(), None, MagicMock(), request, "Who am I?"),
            )

        assert response == ChatResponse(answer="Ada")
