from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Observation:
    """All that a policy knows. The position of the towel is not in here, only in the image."""

    # (height, width, 3), 0 to 255
    image: np.ndarray
    # Same layout as a command: x, y, z, yaw, finger opening
    gripper_state: np.ndarray
