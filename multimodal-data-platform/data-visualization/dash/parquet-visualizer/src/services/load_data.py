import logging

import daft
import pyarrow as pa
from config import MAX_CACHE_SIZE, S3_BROWSER_URL
from utils.lru_cache import LRUCache

logger = logging.getLogger(__name__)


cached_data: LRUCache = LRUCache(maxsize=MAX_CACHE_SIZE)


cached_signal_lists: LRUCache = LRUCache(maxsize=MAX_CACHE_SIZE // 2)


def load_data(  # noqa: C901, PLR0912
    data_source: str,
    event_id: str,
    selected_signals: str | list[str] | None = None,
) -> tuple[dict[str, pa.Table] | None, list[str]]:
    logger.info(f"Loading data for {data_source} event {event_id}...")
    # Create a unique cache key
    cache_key: str = f"{data_source}_{event_id}"

    # Check if we have the signal list cached
    if selected_signals is None and cache_key in cached_signal_lists:
        return None, cached_signal_lists[cache_key]

    # If we already have the column names cached
    if cache_key in cached_data and cached_data[cache_key][1] is not None:
        all_signals: list[str] = cached_data[cache_key][1]
        # If we just need the list of signals (without loading data)
        if selected_signals is None:
            return None, all_signals
    else:
        # Need to fetch column names from the parquet file
        try:
            # Load the metadata to get column names
            df_daft = daft.read_parquet(
                f"{S3_BROWSER_URL}/{data_source}_parquet/{event_id}.parquet",
            )
            all_signals = df_daft.column_names

            # Store the column names in cache
            cached_data[cache_key] = (None, all_signals)
            cached_signal_lists[cache_key] = all_signals  # Cache the signal list

            # If we just need the list of signals (without loading data)
            if selected_signals is None:
                return None, all_signals
        except Exception as e:  # noqa: BLE001
            logger.info(f"Error getting column names: {e = }")

            # Fallback to empty list if we can't get column names
            all_signals = []
            cached_data[cache_key] = (None, all_signals)
            cached_signal_lists[cache_key] = all_signals  # Cache the empty list
            return None, all_signals

    # Handle single signal passed as string
    if isinstance(selected_signals, str):
        selected_signals = [selected_signals]

    # If no signals were selected, return None
    if not selected_signals:
        return None, all_signals

    # Try to load from cache first
    result_tables: dict[str, pa.Table] = {}
    signals_to_load: list[str] = []

    # Check which signals we need to load vs which are in cache
    for signal in selected_signals:
        signal_cache_key: str = f"{cache_key}_{signal}"
        if signal_cache_key in cached_data:
            logger.info(
                f"Using cached data for {data_source} event {event_id}, signal: {signal}",
            )
            result_tables[signal] = cached_data[signal_cache_key]
        else:
            signals_to_load.append(signal)

    # If we have signals to load from parquet
    if signals_to_load:
        # Load only the required columns (_time and the selected signals)
        columns_to_load: list[str] = ["_time", *signals_to_load]
        df_daft = daft.read_parquet(
            f"{S3_BROWSER_URL}/{data_source}_parquet/{event_id}.parquet",
        )
        df_daft = df_daft.select(*columns_to_load)

        # Convert to Arrow Table
        full_table: pa.Table = df_daft.to_arrow()

        # Cache and store each signal separately
        for signal in signals_to_load:
            # Extract just the time and this signal
            signal_table: pa.Table = full_table.select(["_time", signal])
            signal_cache_key = f"{cache_key}_{signal}"
            cached_data[signal_cache_key] = signal_table
            result_tables[signal] = signal_table
            logger.info(
                f"Data loaded and cached for {data_source} event {event_id}, signal: {signal}",
            )
    return result_tables, all_signals
