import numpy as np
import pandas as pd
import pyarrow as pa


# Create a dynamic resampling function that takes visible range into account
def dynamic_downsample(
    table: pa.Table,
    x_column: str,
    y_column: str,
    x_range: tuple[pd.Timestamp, pd.Timestamp] | None = None,
    max_points: int = 10000,
) -> tuple[pd.DatetimeIndex, np.ndarray]:
    # Convert time column to timestamps if it's not already
    x_array: pd.DatetimeIndex = pd.to_datetime(table[x_column].to_numpy(), unit="ns")
    y_array: np.ndarray = table[y_column].to_numpy()

    # Filter by range if specified
    if x_range is not None:
        mask = (x_array >= x_range[0]) & (x_array <= x_range[1])
        x_array = x_array[mask]
        y_array = y_array[mask]

    # If we have fewer points than max_points, return all points
    if len(x_array) <= max_points:
        return x_array, y_array

    # Otherwise, downsample
    step = len(x_array) // max_points
    return x_array[::step], y_array[::step]
