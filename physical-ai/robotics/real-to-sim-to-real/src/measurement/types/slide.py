from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Slide:
    """How far an object has moved in each video frame."""

    times_s: np.ndarray
    distances_m: np.ndarray
