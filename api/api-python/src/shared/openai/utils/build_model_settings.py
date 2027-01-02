from pydantic_ai.settings import ModelSettings
from shared.openai.types.chat_completion_request import ChatCompletionRequest


def build_model_settings(request: ChatCompletionRequest) -> ModelSettings:
    model_settings = ModelSettings()
    if request.temperature is not None:
        model_settings["temperature"] = request.temperature
    if request.max_tokens is not None:
        model_settings["max_tokens"] = request.max_tokens
    return model_settings
