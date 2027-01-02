from typing import Any

import pandas as pd
import plotly.graph_objects as go
import pyarrow as pa
from dash import Input, Output, State, callback
from page_state import StoredEventData
from services.load_data import load_data
from utils.dynamic_downsample import dynamic_downsample


# Callback to update graph based on selections and zoom level
@callback(
    Output("time-series-graph", "figure"),
    Output("sample-info", "children"),
    Input("signal-dropdown", "value"),
    Input("time-series-graph", "relayoutData"),
    State("stored-event-data", "data"),
    prevent_initial_call=True,
)
def update_graph(  # noqa: C901
    signals: str | list[str] | None,
    relayout_data: dict[str, Any] | None,
    stored_data: StoredEventData | None,
) -> tuple[go.Figure, str]:
    if not signals or not stored_data:
        return {}, "No signals selected or no data loaded"

    # Convert to list if it's a single value
    if isinstance(signals, str):
        signals = [signals]
    if not signals:  # If signals is empty list
        return {}, "No signals selected"
    data_source: str = stored_data["data_source"]
    event_id: str = stored_data["event_id"]

    # Load data for all selected signals
    signal_tables: dict[str, pa.Table] | None
    signal_tables, _ = load_data(data_source, event_id, signals)
    if not signal_tables:
        return {}, "Failed to load signals data"

    # Default range is the full dataset
    x_range: tuple[pd.Timestamp, pd.Timestamp] | None = None

    # Get timestamps from the first signal (they should all have the same time base)
    first_signal: str = next(iter(signal_tables.keys()))
    timestamps: pd.DatetimeIndex = pd.to_datetime(
        signal_tables[first_signal]["_time"].to_numpy(),
        unit="ns",
    )
    # Check if we have a zoom event with new x-axis bounds
    if relayout_data and (
        "xaxis.range" in relayout_data or "xaxis.range[0]" in relayout_data
    ):
        if "xaxis.range" in relayout_data:
            x_range = (
                pd.Timestamp(relayout_data["xaxis.range"][0]),
                pd.Timestamp(relayout_data["xaxis.range"][1]),
            )
        else:
            x_range = (
                pd.Timestamp(relayout_data["xaxis.range[0]"]),
                pd.Timestamp(relayout_data["xaxis.range[1]"]),
            )
    # Create the figure
    fig = go.Figure()
    # Add trace for each signal
    for signal in signals:
        if signal in signal_tables:
            # Apply dynamic downsampling
            x_downsampled, y_downsampled = dynamic_downsample(
                signal_tables[signal],
                "_time",
                signal,
                x_range,
            )
            # Add trace
            fig.add_trace(
                go.Scatter(
                    x=x_downsampled,
                    y=y_downsampled,
                    mode="lines",
                    name=signal,
                ),
            )
    # Update layout
    fig.update_layout(
        title=f"{len(signals)} signal(s) selected",
        xaxis={"title": "Time"},
        yaxis={"title": "Value"},
        height=700,
        template="plotly_dark",
        legend={
            "orientation": "v",
            "yanchor": "top",
            "y": 0.99,
            "xanchor": "right",
            "x": 0.99,
        },
    )
    # If we have a specific range, preserve it
    if x_range:
        fig.update_layout(xaxis_range=[x_range[0], x_range[1]])
    # Display information about the visible data
    info_text: str = f"Displaying {len(signals)} signal(s)"
    if x_range:
        visible_start: str = x_range[0].strftime("%Y-%m-%d %H:%M:%S")
        visible_end: str = x_range[1].strftime("%Y-%m-%d %H:%M:%S")
        info_text += f" from {visible_start} to {visible_end}"

        # Calculate what percentage of the full dataset is being shown
        full_range: float = (timestamps.max() - timestamps.min()).total_seconds()
        visible_range: float = (x_range[1] - x_range[0]).total_seconds()
        percentage: float = (visible_range / full_range) * 100
        info_text += f" ({percentage:.2f}% of the full time range)"
    return fig, info_text
