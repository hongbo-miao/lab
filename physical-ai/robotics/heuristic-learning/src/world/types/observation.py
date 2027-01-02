from typing import NamedTuple


class Observation(NamedTuple):
    """Everything the robot knows. The shoulder is at (0, 0)."""

    shoulder_rad: float
    elbow_rad: float
    box_x_m: float
    box_y_m: float
    box_rad: float
    target_x_m: float
    target_y_m: float
    target_rad: float
