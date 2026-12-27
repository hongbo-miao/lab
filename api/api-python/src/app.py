import atexit
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import sentry_sdk
from config import config
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from posthog import Posthog
from posthog.integrations.asgi import PosthogASGIMiddleware
from routers import completions, health, models, motor
from routers.handle_http_exception import handle_http_exception
from sentry_sdk.integrations.fastapi import FastApiIntegration
from shared.ai_observability.ai_observability import (
    attach_ai_turn,
    flush_agent_tracing,
    instrument_memory_client,
    setup_agent_tracing,
)
from shared.lance_db.utils.load_document_lance_db import load_document_lance_db
from shared.memory.services.create_memory_client import create_memory_client
from shared.posthog_logs.posthog_logs import (
    flush_posthog_logs,
    posthog_logger,
    setup_posthog_logs,
)

sentry_sdk.init(
    dsn=config.SENTRY_DSN,
    integrations=[FastApiIntegration()],
    traces_sample_rate=1.0,
    environment=config.ENVIRONMENT,
)

logger = logging.getLogger(__name__)

posthog_client: Posthog | None = None
if config.POSTHOG_PROJECT_TOKEN:
    posthog_client = Posthog(
        config.POSTHOG_PROJECT_TOKEN,
        host=config.POSTHOG_HOST,
        enable_exception_autocapture=True,
        # True keeps prompts and completions of mem0's calls out of PostHog
        privacy_mode=False,
        before_send=attach_ai_turn,
    )
    atexit.register(posthog_client.shutdown)
    setup_agent_tracing(config.POSTHOG_PROJECT_TOKEN, config.POSTHOG_HOST)
    setup_posthog_logs(
        config.POSTHOG_PROJECT_TOKEN,
        config.POSTHOG_HOST,
        config.ENVIRONMENT,
    )
elif config.ENVIRONMENT != "production":
    logger.warning(
        "POSTHOG_PROJECT_TOKEN variable required by PostHog is missing or un-configured, "
        "this causes events to be silently missed. This error stops appearing once "
        "POSTHOG_PROJECT_TOKEN is configured",
    )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    app.state.document_context = load_document_lance_db(
        Path(config.DOCUMENT_LANCE_DB_DIR),
    )
    app.state.httpx_client = httpx.AsyncClient(timeout=30.0)
    app.state.memory_client = create_memory_client()
    if posthog_client:
        instrument_memory_client(app.state.memory_client, posthog_client)
    posthog_logger.info(
        "api started",
        extra={"document_context_loaded": bool(app.state.document_context)},
    )
    yield
    if app.state.document_context:
        del app.state.document_context
    await app.state.httpx_client.aclose()
    if app.state.memory_client:
        del app.state.memory_client
    flush_agent_tracing()
    if posthog_client:
        try:
            posthog_client.flush()
        except Exception:
            logger.warning("Failed to flush PostHog events", exc_info=True)
    flush_posthog_logs()


app = FastAPI(lifespan=lifespan)
app.state.posthog_client = posthog_client
if posthog_client:
    app.add_middleware(PosthogASGIMiddleware, client=posthog_client)
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_headers=["*"],
    allow_methods=["GET", "HEAD", "OPTIONS", "PATCH", "POST", "PUT"],
    allow_origins=["*"],
)
app.include_router(completions.router)
app.include_router(health.router)
app.include_router(models.router)
app.include_router(motor.router)
app.add_exception_handler(HTTPException, handle_http_exception)
