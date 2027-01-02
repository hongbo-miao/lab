import logging

import httpx
from agent.types.chat_dependencies import ChatAgentDependencies
from agent.types.chat_response import ChatResponse
from agent.utils.chat_agent import chat_agent
from mem0 import AsyncMemory
from shared.lance_db.types.document_lance_db_context import DocumentLanceDbContext
from shared.openai.utils.build_prompt import build_prompt

logger = logging.getLogger(__name__)


async def get_answer(
    memory_client: AsyncMemory,
    document_context: DocumentLanceDbContext | None,
    httpx_client: httpx.AsyncClient,
    question: str,
    user_id: str | None,
) -> ChatResponse:
    try:
        result = await chat_agent.run(
            await build_prompt(memory_client, question, user_id),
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
