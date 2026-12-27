import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from mem0 import Memory
from posthog import identify_context
from shared.lance_db.types.document_lance_db_context import DocumentLanceDbContext
from shared.memory.services.get_memory_client import get_memory_client
from shared.openai.types.chat_completion_request import ChatCompletionRequest
from shared.openai.types.chat_completion_response import ChatCompletionResponse
from shared.openai.utils.create_non_streaming_completion import (
    create_non_streaming_completion,
)
from shared.openai.utils.create_streaming_completion import create_streaming_completion
from shared.openai.utils.extract_user_question import extract_user_question
from shared.posthog_logs.posthog_logs import posthog_logger

logger = logging.getLogger(__name__)

router = APIRouter(tags=["completions"])


@router.post("/v1/chat/completions")
async def create_chat_completion(
    request: ChatCompletionRequest,
    fastapi_request: Request,
    memory_client: Annotated[Memory, Depends(get_memory_client)],
) -> ChatCompletionResponse:
    # Attributes everything this request reports to the caller's user
    if request.user_id:
        identify_context(request.user_id)
    try:
        document_context: DocumentLanceDbContext | None = (
            fastapi_request.app.state.document_context
        )
        question = extract_user_question(request)
        log_attributes: dict[str, bool | str] = {"is_streaming": bool(request.stream)}
        if request.user_id:
            log_attributes["posthogDistinctId"] = request.user_id
        posthog_logger.info("chat completion requested", extra=log_attributes)
        if request.stream:
            return StreamingResponse(
                create_streaming_completion(
                    memory_client,
                    request,
                    question,
                    document_context,
                    fastapi_request.app.state.httpx_client,
                    fastapi_request.app.state.posthog_client,
                ),
                media_type="text/event-stream",
                headers={
                    # Prevent intermediaries from buffering server-sent event (SSE)
                    "Cache-Control": "no-cache, no-store, no-transform",
                },
            )
        return await create_non_streaming_completion(
            memory_client,
            request,
            question,
            document_context,
            httpx_client=fastapi_request.app.state.httpx_client,
            posthog_client=fastapi_request.app.state.posthog_client,
        )

    except Exception as error:
        logger.exception("Error in create_chat_completion")
        # Raised as HTTPException below, so PosthogASGIMiddleware never sees it
        posthog_client = fastapi_request.app.state.posthog_client
        if posthog_client and not isinstance(error, HTTPException):
            posthog_client.capture_exception(error)
        raise HTTPException(
            status_code=500,
            detail="Internal server error.",
        ) from None
