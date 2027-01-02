import logging
import time

from config import DEBOUNCE_TIME_MS, MAX_RESULT_NUMBER
from dash import Input, Output, State, callback, callback_context
from dash.exceptions import PreventUpdate
from page_state import StoredEventData, UrlParams
from services.advanced_search import advanced_search

logger = logging.getLogger(__name__)


# Callback to initialize signal search field from URL
@callback(
    Output("signal-search", "value"),
    Input("stored-event-data", "data"),
    State("url-parameters", "data"),
)
def initialize_signal_search(
    stored_data: StoredEventData | None,
    url_params: UrlParams,
) -> str | None:
    if not stored_data:
        return None
    signals = url_params.get("signal", [])
    # For multiple signals in URL, don't set a search term
    # This allows us to display exactly the signals specified in URL
    if signals and isinstance(signals, list) and len(signals) > 0:
        return None
    # For single signal, use it as search term
    if signals and isinstance(signals, str):
        return signals
    return None


# Debounce implementation
@callback(
    Output("debounce-interval", "disabled"),
    Output("last-search-time", "data"),
    Input("signal-search", "value"),
)
def handle_search_input(search_term: str | None) -> tuple[bool, float]:  # noqa: ARG001
    # Enable the interval and record the current time
    current_time: float = time.time() * 1000  # Convert to milliseconds
    return False, current_time


@callback(
    Output("debounced-search", "data"),
    Input("debounce-interval", "n_intervals"),
    Input("last-search-time", "data"),
    State("signal-search", "value"),
    State("debounced-search", "data"),
)
def update_debounced_search(
    n_intervals: int,  # noqa: ARG001
    last_time: float,
    current_search: str | None,
    previous_search: str | None,
) -> str | None:
    # Check if enough time has passed since the last input
    current_time: float = time.time() * 1000
    if (
        current_time - last_time >= DEBOUNCE_TIME_MS
        and current_search != previous_search
    ):
        return current_search
    raise PreventUpdate


# Callback to update dropdown loading indicator
@callback(
    Output("dropdown-loading-indicator", "children"),
    Input("signal-search", "value"),
    Input("signal-dropdown", "options"),
)
def update_dropdown_status(
    search_term: str | None,
    options: list[dict[str, str]] | None,
) -> str:
    if not search_term:
        return ""

    num_options: int = len(options) if options else 0
    if num_options == 0:
        if search_term.strip() == "":
            return ""
        return "No matches found. Try a different search term."
    if num_options >= MAX_RESULT_NUMBER:
        return f"Found {num_options}+ matches for '{search_term}'. Showing top {num_options} results."
    return f"Found {num_options} matches for '{search_term}'."


# Callback to update signal dropdown options based on search input
@callback(
    Output("signal-dropdown", "options"),
    Output("signal-dropdown", "value", allow_duplicate=True),
    Input("debounced-search", "data"),  # Use debounced search term
    Input("stored-event-data", "data"),
    State("signal-dropdown", "value"),
    State("url-parameters", "data"),
    prevent_initial_call=True,
)
def update_signal_dropdown(  # noqa: C901
    search_term: str | None,
    stored_data: StoredEventData | None,
    current_signal_values: list[str] | None,
    url_params: UrlParams,
) -> tuple[list[dict[str, str]], list[str]]:
    if not stored_data:
        return [], []

    ctx = callback_context

    triggered_id: str | None = (
        ctx.triggered[0]["prop_id"].split(".")[0] if ctx.triggered else None
    )
    try:
        all_signals: list[str] = stored_data.get("signals", [])
        # Filter signals based on search term if provided
        if search_term:
            filtered_signals: list[str] = advanced_search(
                all_signals,
                search_term,
                stored_data["data_source"],
                stored_data["event_id"],
            )
        # If no search term, show specified signals or none
        elif current_signal_values:
            # If we already have selections, just keep those
            filtered_signals = [s for s in current_signal_values if s in all_signals]
        else:
            # Default to empty when no search term and no selections
            filtered_signals = []

        # Create dropdown options
        options: list[dict[str, str]] = [
            {"label": signal, "value": signal} for signal in filtered_signals
        ]
        logger.info(
            f"Created {len(options)} dropdown options. First 3: {options[:3] if options else 'none'}",
        )

        # If the trigger was a search term change, we should consider selecting the first option
        values: list[str] = []
        if (
            triggered_id == "debounced-search"
            and search_term
            and options
            and not current_signal_values
        ):
            values = [options[0]["value"]]
            logger.info(f"Auto-selecting first option: {values[0]}")
            return options, values

        # Get signals from URL if available
        signals_from_url = url_params.get("signal", [])

        # If there are signals in the URL, use them
        if signals_from_url:
            # Filter to only include signals that are in our available options
            valid_signals: list[str] = (
                [s for s in signals_from_url if s in all_signals]
                if isinstance(signals_from_url, list)
                else []
            )
            if valid_signals:
                return [
                    {"label": signal, "value": signal} for signal in valid_signals
                ], valid_signals

        # If we already have selections, keep them
        if current_signal_values:
            if isinstance(current_signal_values, str):
                current_signal_values = [current_signal_values]
            # Keep only values that are valid signals
            values = [s for s in current_signal_values if s in all_signals]
    except Exception:
        logger.exception("Error updating signal dropdown")
        return [], []
    else:
        return options, values
