from dataclasses import dataclass

from task.types.camera import Camera
from world.types.physics import Physics


@dataclass(frozen=True)
class Conditions:
    """Everything about one table that the robot is not told."""

    physics: Physics
    camera: Camera
