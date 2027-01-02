from config import DATA_SOURCES
from dash import Input, Output, State, callback
from page_state import StoredEventData, UrlParams
from services.get_event_ids import get_event_ids
from services.load_data import load_data


# Initialize the data source dropdown from URL parameters
@callback(
    Output("data-source-dropdown", "value"),
    Input("url-parameters", "data"),
)
def initialize_data_source(url_params: UrlParams) -> str | None:
    data_source = url_params.get("data_source")
    if data_source in DATA_SOURCES:
        return data_source
    return None


# Callback to update event ID dropdown when data source changes
@callback(
    Output("event-id-dropdown", "options"),
    Output("event-id-dropdown", "disabled"),
    Output("loading-status", "children"),
    Input("data-source-dropdown", "value"),
)
def update_event_ids(
    data_source: str | None,
) -> tuple[list[dict[str, str]], bool, str]:
    if data_source not in DATA_SOURCES:
        return [], True, "Select a data source first"
    try:
        event_ids: list[str] = get_event_ids(data_source)
        # Sort event IDs from Z to A
        event_ids.sort(reverse=True)
        options: list[dict[str, str]] = [
            {"label": event_id, "value": event_id} for event_id in event_ids
        ]
    except Exception as e:  # noqa: BLE001
        return [], True, f"Error loading event IDs for {data_source}: {e = }"
    else:
        return (
            options,
            False,
            f"Selected data source: {data_source}. Now select an event ID.",
        )


# Callback to set the event ID from URL parameters after options are loaded
@callback(
    Output("event-id-dropdown", "value"),
    Input("event-id-dropdown", "options"),
    State("url-parameters", "data"),
    State("event-id-dropdown", "value"),
)
def set_event_id_from_url(
    event_options: list[dict[str, str]],
    url_params: UrlParams,
    current_value: str | None,
) -> str | None:
    # If there's already a value selected, don't override it
    if current_value:
        return current_value
    event_id = url_params.get("event_id")
    if event_id and event_options:
        # Check if the event_id from URL is in the available options
        event_values: list[str] = [opt["value"] for opt in event_options]
        if event_id in event_values:
            return event_id
    return None


# Callback to load data when event ID changes
@callback(
    Output("loading-status", "children", allow_duplicate=True),
    Output("visualization-container", "style"),
    Output("stored-event-data", "data"),
    Input("event-id-dropdown", "value"),
    State("data-source-dropdown", "value"),
    prevent_initial_call=True,
)
def load_data_on_event_change(
    selected_event_id: str | None,
    data_source: str | None,
) -> tuple[str, dict[str, str], StoredEventData | None]:
    if not selected_event_id or not data_source:
        return (
            "Select a data source and event ID to load data",
            {"display": "none"},
            None,
        )
    try:
        # Just get the list of signals without loading actual data
        _, all_signals = load_data(data_source, selected_event_id)
        # Store information about the loaded event
        stored_data: StoredEventData = {
            "data_source": data_source,
            "event_id": selected_event_id,
            "signals": all_signals,
        }
        # Count signals
        signal_count: int = len(all_signals)
    except Exception as e:  # noqa: BLE001
        return f"Error loading data: {e = }", {"display": "none"}, None
    else:
        return (
            f"Data loaded for {data_source} event {selected_event_id}. Total signals available: {signal_count}.",
            {"display": "block"},
            stored_data,
        )
