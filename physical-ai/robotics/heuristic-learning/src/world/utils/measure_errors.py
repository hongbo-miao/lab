import numpy as np


def measure_position_errors(places: np.ndarray, targets: np.ndarray) -> np.ndarray:
    return np.linalg.norm(places[..., :2] - targets[..., :2], axis=-1)


def measure_angle_errors(boxes: np.ndarray, targets: np.ndarray) -> np.ndarray:
    """Return at most a quarter turn, because the box looks the same after half a turn."""
    differences = boxes[..., 2] - targets[..., 2]
    return np.abs((differences + np.pi / 2) % np.pi - np.pi / 2)
