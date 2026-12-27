import asyncio
import logging
from collections.abc import AsyncGenerator

import httpx
from agent.types.chat_dependencies import ChatAgentDependencies
from agent.types.chat_response import ChatResponse
from agent.utils.chat_agent import chat_agent
from mem0 import Memory
from posthog import Posthog
from shared.lance_db.types.document_lance_db_context import DocumentLanceDbContext
from shared.openai.utils.build_prompt import build_prompt
from shared.posthog_logs.posthog_logs import posthog_logger

logger = logging.getLogger(__name__)


async def stream_answer(
    memory_client: Memory,
    document_context: DocumentLanceDbContext | None,
    httpx_client: httpx.AsyncClient,
    question: str,
    user_id: str | None,
    posthog_client: Posthog | None,
) -> AsyncGenerator[str]:
    try:
        async with chat_agent.run_stream(
            build_prompt(memory_client, question, user_id),
            deps=ChatAgentDependencies(
                document_context=document_context,
                httpx_client=httpx_client,
            ),
        ) as response:
            prev_text = ""
            last_item = ChatResponse()
            async for item in response.stream(debounce_by=0.01):
                last_item = item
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
    except Exception as error:
        logger.exception("Error in stream_answer")
        posthog_logger.error(
            "chat completion failed",
            extra={"is_streaming": True, "error_type": type(error).__name__},
        )
        if posthog_client:
            posthog_client.capture(
                "chat_completion_failed",
                properties={
                    "is_streaming": True,
                    "error_type": type(error).__name__,
                },
            )
        yield "I encountered an error while streaming the answer. Please try again."
    else:
        if posthog_client:
            posthog_client.capture(
                "chat_completion_generated",
                properties={
                    "is_streaming": True,
                    "question_length": len(question),
                    "answer_length": len(prev_text),
                    "retrieved_chunk_count": len(last_item.relevant_chunks),
                    "source_document_count": len(last_item.source_pdf_set),
                },
            )
