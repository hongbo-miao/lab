from pydantic_ai.messages import (
    ModelMessage,
    ModelRequest,
    ModelResponse,
    SystemPromptPart,
    TextPart,
    UserPromptPart,
)
from shared.openai.types.chat_completion_request import ChatCompletionRequest
from shared.openai.types.role import Role


def build_message_history(request: ChatCompletionRequest) -> list[ModelMessage]:
    last_user_index = max(
        (
            index
            for index, message in enumerate(request.messages)
            if message.role == Role.USER
        ),
        default=0,
    )
    message_history: list[ModelMessage] = []
    for message in request.messages[:last_user_index]:
        match message.role:
            case Role.SYSTEM:
                message_history.append(
                    ModelRequest(parts=[SystemPromptPart(content=message.content)]),
                )
            case Role.USER:
                message_history.append(
                    ModelRequest(parts=[UserPromptPart(content=message.content)]),
                )
            case Role.ASSISTANT:
                message_history.append(
                    ModelResponse(parts=[TextPart(content=message.content)]),
                )
    return message_history
