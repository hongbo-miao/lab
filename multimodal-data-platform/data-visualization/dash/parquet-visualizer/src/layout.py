from config import DATA_SOURCES, DEBOUNCE_TIME_MS
from dash import dcc, html

# Define layout with data source dropdown and event_id dropdown
layout = html.Div(
    [
        dcc.Location(id="url", refresh=False),  # URL tracking component
        html.H1("Parquet Visualizer"),
        html.Div(
            [
                html.Label("Select data source:"),
                dcc.Dropdown(
                    id="data-source-dropdown",
                    options=[{"label": ds, "value": ds} for ds in DATA_SOURCES],
                    value=None,
                    placeholder="Select a data source",
                ),
            ],
            style={"width": "100%", "margin": "10px 0"},
        ),
        html.Div(
            [
                html.Label("Select event ID:"),
                dcc.Dropdown(
                    id="event-id-dropdown",
                    options=[],  # Will be populated based on data source selection
                    value=None,
                    placeholder="Select a data source first",
                    disabled=True,
                ),
            ],
            style={"width": "100%", "margin": "10px 0"},
        ),
        html.Div(
            id="loading-status",
            children="Select a data source and event ID to load data",
        ),
        html.Div(
            id="visualization-container",
            children=[
                html.Div(
                    [
                        html.Label("Search and select signals:"),
                        dcc.Input(
                            id="signal-search",
                            type="text",
                            placeholder="Type to search signals...",
                            style={"width": "100%", "margin": "10px 0"},
                        ),
                        # Add loading status indicator for search results
                        html.Div(
                            id="dropdown-loading-indicator",
                            style={"margin": "5px 0", "color": "#aaa"},
                        ),
                        dcc.Dropdown(
                            id="signal-dropdown",
                            placeholder="Type in the search box above to find signals",
                            multi=True,  # Enable multiple selection
                            style={"width": "100%", "margin": "10px 0"},
                            optionHeight=30,  # Slightly smaller option height for more compact display
                            maxHeight=400,  # Ensure dropdown doesn't get too large
                        ),
                    ],
                    style={"width": "100%", "margin": "10px 0"},
                ),
                # Add loading wrapper around the graph
                dcc.Loading(
                    id="graph-loading",
                    type="circle",
                    children=[
                        dcc.Graph(id="time-series-graph"),
                    ],
                ),
                html.Div(id="sample-info", style={"margin": "10px 0"}),
            ],
        ),
        # Store component to keep track of loaded data and signal structure
        dcc.Store(id="stored-event-data", data=None),
        # Store URL parameters for initialization
        dcc.Store(id="url-parameters", data={}),
        # Flag to track initialization
        dcc.Store(id="initialization-status", data={"is_initialized": False}),
        # Store for debounced search term
        dcc.Store(id="debounced-search", data=None),
        # Interval for debouncing
        dcc.Interval(
            id="debounce-interval",
            interval=DEBOUNCE_TIME_MS,
            n_intervals=0,
            disabled=True,
        ),
        # Store timestamp of last search input
        dcc.Store(id="last-search-time", data=0),
    ],
)
