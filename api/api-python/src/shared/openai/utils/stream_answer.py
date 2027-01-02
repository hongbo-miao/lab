import asyncio
import logging
from collections.abc import AsyncGenerator

import httpx
from agent.types.chat_dependencies import ChatAgentDependencies
from agent.utils.chat_agent import chat_agent
from mem0 import AsyncMemory
from shared.lance_db.types.document_lance_db_context import DocumentLanceDbContext
from shared.openai.types.chat_completion_request import ChatCompletionRequest
from shared.openai.utils.build_message_history import build_message_history
from shared.openai.utils.build_model_settings import build_model_settings
from shared.openai.utils.build_prompt import build_prompt

logger = logging.getLogger(__name__)


async def stream_answer(
    memory_client: AsyncMemory,
    document_context: DocumentLanceDbContext | None,
    httpx_client: httpx.AsyncClient,
    request: ChatCompletionRequest,
    question: str,
) -> AsyncGenerator[str]:
    try:
        async with chat_agent.run_stream(
            await build_prompt(memory_client, question, request.user_id),
            message_history=build_message_history(request),
            model_settings=build_model_settings(request),
            deps=ChatAgentDependencies(
                document_context=document_context,
                httpx_client=httpx_client,
            ),
        ) as response:
            prev_text = ""
            async for item in response.stream_output(debounce_by=0.01):
                current_text = item.answer
                if not current_text:
                    continue

                # Emit only the delta from the last seen content
                if current_text.startswith(prev_text):
                    delta_text = current_text[len(prev_text) :]
                else:
                    # Fallback if the stream resets or diverges
                    delta_text = current_text
                prev_text = current_text

                if not delta_text:
                    continue

                yield delta_text
                # Flush
                await asyncio.sleep(0)
    except Exception:
        logger.exception("Error in stream_answer")
        yield "I encountered an error while streaming the answer. Please try again."
