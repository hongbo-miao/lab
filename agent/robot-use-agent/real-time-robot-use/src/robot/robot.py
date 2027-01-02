import math
import random

import numpy as np
from robot.constants import (
    CAMERA_CENTER_PX,
    CAMERA_FOCAL_PX,
    CAMERA_HEIGHT_M,
    CAMERA_X_M,
    CAMERA_Y_M,
    CONTROL_STEP_S,
    CUBE_HALF_SIZE_M,
    MAX_FINGER_OPENING_M,
    OBJECTS,
    PLATE_HALF_HEIGHT_M,
)
from robot.simulator import Simulator
from robot.types.measurement import Measurement, Sighting

MAX_SPEED_M_S = 0.5
MAX_YAW_RATE_DEG_S = 120
# Cameras are less exact from far away
ERROR_PER_METER = 0.05
MIN_ERROR_M = 0.001
MIN_HOLDING_GAP_M = 0.004


class Robot:
    """The `robot` object that the model's Python uses."""

    def __init__(self, simulator: Simulator, rng: random.Random) -> None:
        self._simulator = simulator
        self._rng = rng
        self._has_grasped = False
        self.measured_before_grasp: list[str] = []

    def measure(self, name: str) -> Measurement:
        """Give the 3D position in meters, so that the model does no 3D math."""
        if name not in OBJECTS:
            message = f"there is no {name!r}"
            raise ValueError(message)
        if not self._has_grasped:
            self.measured_before_grasp.append(name)
        position = self._simulator.position(name)
        distance = float(np.linalg.norm(position - self._simulator.hand_position))
        error = max(MIN_ERROR_M, ERROR_PER_METER * distance)
        is_plate = name == "plate"
        return Measurement(
            name=name,
            x=round(float(position[0]) + self._rng.gauss(0, error), 3),
            y=round(float(position[1]) + self._rng.gauss(0, error), 3),
            top=round(
                float(position[2])
                + (PLATE_HALF_HEIGHT_M if is_plate else CUBE_HALF_SIZE_M),
                3,
            ),
            yaw=0.0 if is_plate else round(self._simulator.yaw(name)),
        )

    def look(self, name: str) -> Sighting:
        """Give only the place in the picture, so that the model has to do the 3D math."""
        measurement = self.measure(name)
        depth = CAMERA_HEIGHT_M - measurement.top
        scale = CAMERA_FOCAL_PX / depth
        return Sighting(
            name=name,
            column=round(CAMERA_CENTER_PX + (measurement.y - CAMERA_Y_M) * scale),
            row=round(CAMERA_CENTER_PX + (measurement.x - CAMERA_X_M) * scale),
            depth=round(depth, 3),
            yaw=measurement.yaw,
        )

    def goto(self, x: float, y: float, z: float, yaw: float | None = None) -> None:
        """Move the hand in a straight line."""
        if not (0.2 <= x <= 0.95 and abs(y) <= 0.5 and 0 <= z <= 0.5):
            message = "out of reach"
            raise ValueError(message)
        start = self._simulator.data.ctrl[:4].copy()
        target_yaw = start[3] if yaw is None else math.radians(yaw)
        target = np.array([x, y, z, target_yaw], dtype=float)
        duration = max(
            float(np.linalg.norm(target[:3] - start[:3])) / MAX_SPEED_M_S,
            abs(math.degrees(target[3] - start[3])) / MAX_YAW_RATE_DEG_S,
        )
        step_count = max(1, math.ceil(duration / CONTROL_STEP_S))
        for step in range(1, step_count + 1):
            self._simulator.data.ctrl[:4] = start + (target - start) * step / step_count
            self._simulator.step()
        self._wait(3)

    def open(self) -> None:
        self._simulator.data.ctrl[4:6] = MAX_FINGER_OPENING_M
        self._wait(8)

    def close(self) -> bool:
        """Close the fingers, and tell whether they hold something."""
        self._has_grasped = True
        self._simulator.data.ctrl[4:6] = 0
        self._wait(8)
        return self._simulator.finger_gap > MIN_HOLDING_GAP_M

    def _wait(self, step_count: int) -> None:
        for _ in range(step_count):
            self._simulator.step()
