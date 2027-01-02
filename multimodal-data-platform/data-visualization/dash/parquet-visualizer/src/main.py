import logging

import plotly.io as pio
from callbacks import event, graph, signal_search, url  # noqa: F401
from dash import Dash
from layout import layout

logger = logging.getLogger(__name__)

pio.templates.default = "plotly_dark"

app = Dash(__name__, suppress_callback_exceptions=True, title="Parquet Visualizer")
app.layout = layout

server = app.server
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    logger.info("Starting Dash server...")
    app.run(debug=False, port=8050)
