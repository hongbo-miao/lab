"""PostHog Logs over OTLP, for the lines written to posthog_logger only."""

import logging
from typing import Any

logger = logging.getLogger(__name__)

# Not propagated, so these lines and the app's other logs stay separate
posthog_logger = logging.getLogger("api_python.posthog")
posthog_logger.setLevel(logging.INFO)
posthog_logger.propagate = False
posthog_logger.addHandler(logging.NullHandler())

_logger_provider: Any = None


def setup_posthog_logs(
    project_token: str,
    host: str | None,
    environment: str,
) -> None:
    """Export posthog_logger's lines to PostHog in the background."""
    global _logger_provider  # noqa: PLW0603
    if _logger_provider:
        return
    if not host:
        if environment != "production":
            logger.warning(
                "POSTHOG_HOST variable required by PostHog is missing or "
                "un-configured, this causes events to be silently missed. This error "
                "stops appearing once POSTHOG_HOST is configured",
            )
        return
    try:
        from opentelemetry.exporter.otlp.proto.http._log_exporter import (  # noqa: PLC0415
            OTLPLogExporter,
        )
        from opentelemetry.sdk._logs import (  # noqa: PLC0415
            LoggerProvider,
            LoggingHandler,
        )
        from opentelemetry.sdk._logs.export import (  # noqa: PLC0415
            BatchLogRecordProcessor,
        )
        from opentelemetry.sdk.resources import Resource  # noqa: PLC0415

        # Private provider, not registered globally
        provider = LoggerProvider(
            resource=Resource.create(
                {
                    "service.name": "api-python",
                    "deployment.environment": environment,
                },
            ),
        )
        provider.add_log_record_processor(
            BatchLogRecordProcessor(
                OTLPLogExporter(
                    endpoint=f"{host.rstrip('/')}/i/v1/logs",
                    headers={"Authorization": f"Bearer {project_token}"},
                    timeout=3,
                ),
            ),
        )
        posthog_logger.addHandler(LoggingHandler(logger_provider=provider))
        _logger_provider = provider
    except Exception:
        logger.warning("Failed to set up PostHog logs", exc_info=True)


def flush_posthog_logs() -> None:
    if _logger_provider:
        try:
            _logger_provider.force_flush(timeout_millis=3000)
        except Exception:
            logger.warning("Failed to flush PostHog logs", exc_info=True)
