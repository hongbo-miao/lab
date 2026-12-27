from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Demonstration:
    # (step, height, width, 3), 0 to 255
    images: np.ndarray
    # (step, 5)
    gripper_states: np.ndarray
    # (step, 5), the command that was given after seeing the image
    commands: np.ndarray
