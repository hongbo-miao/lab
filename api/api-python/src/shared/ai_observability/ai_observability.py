"""PostHog AI Observability for the chat agent and the mem0 memory calls."""

import logging
import uuid
from collections.abc import AsyncGenerator, Awaitable, Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from typing import Any

from mem0 import Memory
from posthog import Posthog, identify_context, new_context, tag
from pydantic_ai import Agent

logger = logging.getLogger(__name__)

# The API has no conversation id, so one process run is one session
AI_SESSION_ID = str(uuid.uuid4())

_turn_trace_id: ContextVar[str | None] = ContextVar("ai_turn_trace_id", default=None)
_tracer_provider: Any = None


def setup_agent_tracing(project_token: str, host: str | None) -> None:
    """Send Pydantic AI's generation and tool spans to PostHog."""
    global _tracer_provider  # noqa: PLW0603
    try:
        from opentelemetry.sdk.trace import TracerProvider  # noqa: PLC0415
        from posthog.ai.otel import PostHogSpanProcessor  # noqa: PLC0415
        from pydantic_ai.models.instrumented import (  # noqa: PLC0415
            InstrumentationSettings,
        )

        # Private provider, so Sentry's tracing setup is left alone
        provider = TracerProvider()
        host_option = {"host": host} if host else {}
        provider.add_span_processor(
            PostHogSpanProcessor(api_key=project_token, **host_option),
        )
        Agent.instrument_all(
            InstrumentationSettings(tracer_provider=provider, include_content=True),
        )
        _tracer_provider = provider
    except Exception:
        logger.warning("Failed to set up PostHog agent tracing", exc_info=True)


def flush_agent_tracing() -> None:
    if _tracer_provider:
        try:
            _tracer_provider.force_flush(timeout_millis=3000)
        except Exception:
            logger.warning("Failed to flush PostHog AI spans", exc_info=True)


def instrument_memory_client(memory_client: Memory, posthog_client: Posthog) -> None:
    """Swap mem0's OpenAI clients for PostHog's wrapper with the same settings."""
    try:
        from openai import OpenAI  # noqa: PLC0415
        from posthog.ai.openai import OpenAI as PostHogOpenAI  # noqa: PLC0415

        for component in (memory_client.llm, memory_client.embedding_model):
            client = getattr(component, "client", None)
            if isinstance(client, OpenAI):
                component.client = PostHogOpenAI(
                    posthog_client=posthog_client,
                    api_key=client.api_key,
                    base_url=client.base_url,
                    organization=client.organization,
                    project=client.project,
                    timeout=client.timeout,
                    max_retries=client.max_retries,
                )
    except Exception:
        logger.warning("Failed to instrument mem0 for PostHog", exc_info=True)


def attach_ai_turn(event: dict[str, Any]) -> dict[str, Any]:
    """PostHog before_send hook.

    mem0 makes its own OpenAI calls, so the turn's trace id cannot be passed to them.
    """
    trace_id = _turn_trace_id.get()
    if trace_id and event.get("event") in ("$ai_generation", "$ai_embedding"):
        event["properties"]["$ai_trace_id"] = trace_id
        event["properties"]["$ai_session_id"] = AI_SESSION_ID
    return event


@contextmanager
def ai_turn(user_id: str | None) -> Iterator[None]:
    """Group every model call made for one chat completion into one trace."""
    with new_context(capture_exceptions=False):
        if user_id:
            identify_context(user_id)
        tag("$ai_session_id", AI_SESSION_ID)
        if _tracer_provider is None:
            yield
            return

        from opentelemetry import trace  # noqa: PLC0415

        with _tracer_provider.get_tracer(__name__).start_as_current_span(
            "ai.chat_turn",
            # Start a new root, not a child of a span PostHog never receives
            context=trace.set_span_in_context(trace.INVALID_SPAN),
        ) as span:
            token = _turn_trace_id.set(f"{span.get_span_context().trace_id:032x}")
            try:
                yield
            finally:
                _turn_trace_id.reset(token)


def trace_turn[T](
    create_completion: Callable[..., Awaitable[T]],
) -> Callable[..., Awaitable[T]]:
    @wraps(create_completion)
    async def wrapper(
        memory_client: Memory,
        request: Any,  # noqa: ANN401
        *args: Any,  # noqa: ANN401
        **kwargs: Any,  # noqa: ANN401
    ) -> T:
        with ai_turn(request.user_id):
            return await create_completion(memory_client, request, *args, **kwargs)

    return wrapper


def trace_streaming_turn(
    create_completion: Callable[..., AsyncGenerator[str]],
) -> Callable[..., AsyncGenerator[str]]:
    @wraps(create_completion)
    async def wrapper(
        memory_client: Memory,
        request: Any,  # noqa: ANN401
        *args: Any,  # noqa: ANN401
        **kwargs: Any,  # noqa: ANN401
    ) -> AsyncGenerator[str]:
        with ai_turn(request.user_id):
            async for chunk in create_completion(
                memory_client,
                request,
                *args,
                **kwargs,
            ):
                yield chunk

    return wrapper
