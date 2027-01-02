import logging

import httpx
from agent.types.chat_dependencies import ChatAgentDependencies
from agent.types.chat_response import ChatResponse
from agent.utils.chat_agent import chat_agent
from mem0 import AsyncMemory
from shared.lance_db.types.document_lance_db_context import DocumentLanceDbContext
from shared.openai.types.chat_completion_request import ChatCompletionRequest
from shared.openai.utils.build_message_history import build_message_history
from shared.openai.utils.build_model_settings import build_model_settings
from shared.openai.utils.build_prompt import build_prompt

logger = logging.getLogger(__name__)


async def get_answer(
    memory_client: AsyncMemory,
    document_context: DocumentLanceDbContext | None,
    httpx_client: httpx.AsyncClient,
    request: ChatCompletionRequest,
    question: str,
) -> ChatResponse:
    try:
        result = await chat_agent.run(
            await build_prompt(memory_client, question, request.user_id),
            message_history=build_message_history(request),
            model_settings=build_model_settings(request),
            deps=ChatAgentDependencies(
                document_context=document_context,
                httpx_client=httpx_client,
            ),
        )
    except Exception:
        logger.exception("Error in get_answer")
        return ChatResponse(
            answer="I encountered an error while processing your question. Please try again.",
            relevant_chunks=[],
            confidence_scores=[],
            source_pdf_set=set(),
        )
    else:
        return result.output
