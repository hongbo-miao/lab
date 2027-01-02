import numpy as np
from training.utils.create_features import get_box_angles, locate_elbows_and_fingers
from training.utils.rotate import rotate
from world.push_world import MAX_JOINT_SPEED

MAX_FINGER_SPEED = 0.3


def create_joint_speeds(
    observations: np.ndarray,
    finger_actions: np.ndarray,
) -> np.ndarray:
    """Turn finger speeds, seen from the box, into joint speeds between -1 and 1."""
    elbows, fingers = locate_elbows_and_fingers(observations[:, :2])
    forearms = fingers - elbows
    speeds = rotate(
        MAX_FINGER_SPEED * np.clip(finger_actions, -1, 1),
        get_box_angles(observations),
    )
    determinants = fingers[:, 0] * forearms[:, 1] - fingers[:, 1] * forearms[:, 0]
    joint_speeds = (
        np.column_stack(
            [(speeds * forearms).sum(axis=1), -(speeds * fingers).sum(axis=1)],
        )
        / determinants[:, None]
    )
    fastest = np.abs(joint_speeds).max(axis=1, keepdims=True)
    return joint_speeds / np.maximum(fastest, MAX_JOINT_SPEED)
