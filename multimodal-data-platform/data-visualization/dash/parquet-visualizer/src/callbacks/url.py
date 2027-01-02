import logging
import urllib.parse

from dash import Input, Output, State, callback, callback_context
from dash.exceptions import PreventUpdate
from page_state import InitStatus, UrlParams

logger = logging.getLogger(__name__)


# Parse URL parameters when the app loads
@callback(
    Output("url-parameters", "data"),
    Output("initialization-status", "data"),
    Input("url", "href"),
    State("initialization-status", "data"),
)
def parse_url_parameters(
    href: str | None,
    initialization_status: InitStatus,
) -> tuple[UrlParams, InitStatus]:
    if initialization_status.get("is_initialized", False):
        # Avoid re-initializing if already done
        raise PreventUpdate
    if not href:
        return {}, {"is_initialized": True}
    try:
        # Parse the URL parameters
        parsed_url = urllib.parse.urlparse(href)
        query_params = urllib.parse.parse_qs(parsed_url.query)
        # Extract the parameters
        params: UrlParams = {
            "data_source": query_params.get("data_source", [None])[0],
            "event_id": query_params.get("event_id", [None])[0],
            "signal": query_params.get("signal", []),  # Get signals as a list
        }
    except Exception as e:  # noqa: BLE001
        logger.info(f"Error parsing URL parameters: {e = }")
        return {}, {"is_initialized": True}
    else:
        return params, {"is_initialized": True}


# Callback to update URL when selections change
@callback(
    Output("url", "search"),
    Input("data-source-dropdown", "value"),
    Input("event-id-dropdown", "value"),
    Input("signal-dropdown", "value"),
    State("initialization-status", "data"),
)
def update_url(
    data_source: str | None,
    event_id: str | None,
    signals: list[str] | None,
    initialization_status: InitStatus,
) -> str:
    if not initialization_status.get("is_initialized", False):
        raise PreventUpdate
    ctx = callback_context
    if not ctx.triggered:
        raise PreventUpdate
    # Build the query parameters
    params: dict[str, str | list[str]] = {}
    if data_source:
        params["data_source"] = data_source
    if event_id:
        params["event_id"] = event_id
    # Handle multiple signals
    if signals:
        if isinstance(signals, list):
            # Create a list of signal parameters
            signal_params: list[tuple[str, str]] = [
                ("signal", signal) for signal in signals
            ]
            # Return the constructed URL
            query_parts: list[str] = []
            if data_source:
                query_parts.append(f"data_source={urllib.parse.quote(data_source)}")
            if event_id:
                query_parts.append(f"event_id={urllib.parse.quote(event_id)}")
            for param, value in signal_params:
                query_parts.append(f"{param}={urllib.parse.quote(value)}")
            return "?" + "&".join(query_parts)
        # Single signal (shouldn't happen with multi=True)
        params["signal"] = signals
    # Create the URL query string
    query_string: str = urllib.parse.urlencode(
        params,
        doseq=True,
    )  # doseq=True handles lists
    return f"?{query_string}" if query_string else ""
