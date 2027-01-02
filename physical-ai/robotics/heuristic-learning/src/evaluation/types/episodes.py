import math
from dataclasses import dataclass

import numpy as np
from world.utils.measure_errors import measure_angle_errors, measure_position_errors

MAX_POSITION_ERROR_M = 0.02
MAX_ANGLE_ERROR_RAD = math.radians(10)
HOLD_STEP_COUNT = 10


@dataclass(frozen=True)
class Episodes:
    """What happened in many episodes. The first axis is the step."""

    joints: np.ndarray
    fingers: np.ndarray
    boxes: np.ndarray
    targets: np.ndarray

    @property
    def successes(self) -> np.ndarray:
        """The box must lie on the target for the whole last half second."""
        boxes = self.boxes[-HOLD_STEP_COUNT:]
        is_in_place = (
            measure_position_errors(boxes, self.targets) < MAX_POSITION_ERROR_M
        )
        is_turned = measure_angle_errors(boxes, self.targets) < MAX_ANGLE_ERROR_RAD
        return (is_in_place & is_turned).all(axis=0)
