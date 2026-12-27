import logging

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


async def get_answer(
    memory_client: Memory,
    document_context: DocumentLanceDbContext | None,
    httpx_client: httpx.AsyncClient,
    question: str,
    user_id: str | None,
    posthog_client: Posthog | None,
) -> ChatResponse:
    try:
        result = await chat_agent.run(
            build_prompt(memory_client, question, user_id),
            deps=ChatAgentDependencies(
                document_context=document_context,
                httpx_client=httpx_client,
            ),
        )
    except Exception as e:
        logger.exception("Error in get_answer")
        posthog_logger.error(
            "chat completion failed",
            extra={"is_streaming": False, "error_type": type(e).__name__},
        )
        if posthog_client:
            posthog_client.capture(
                "chat_completion_failed",
                properties={
                    "is_streaming": False,
                    "error_type": type(e).__name__,
                },
            )
        return ChatResponse(
            answer=f"I encountered an error while processing your question: {e!s}",
            relevant_chunks=[],
            confidence_scores=[],
            source_pdf_set=set(),
        )
    else:
        if posthog_client:
            posthog_client.capture(
                "chat_completion_generated",
                properties={
                    "is_streaming": False,
                    "question_length": len(question),
                    "answer_length": len(result.output.answer),
                    "retrieved_chunk_count": len(result.output.relevant_chunks),
                    "source_document_count": len(result.output.source_pdf_set),
                },
            )
        return result.output
