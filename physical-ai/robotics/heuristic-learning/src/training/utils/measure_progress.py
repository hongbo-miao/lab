import numpy as np
from world.push_world import PushWorld
from world.utils.measure_errors import measure_angle_errors, measure_position_errors

METERS_PER_RADIAN = 0.05


def measure_progress(world: PushWorld) -> np.ndarray:
    """Score the situation: box close to the target, turned the right way, finger near the box."""
    boxes = world.boxes
    errors = measure_position_errors(
        boxes,
        world.targets,
    ) + METERS_PER_RADIAN * measure_angle_errors(boxes, world.targets)
    finger_gaps = measure_position_errors(world.fingers, boxes)
    # The second term makes the last centimeters count more
    return -errors + 0.2 * np.exp(-errors / 0.03) - 0.2 * np.maximum(finger_gaps, 0.1)
