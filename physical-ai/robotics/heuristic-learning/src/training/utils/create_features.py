import numpy as np
import torch
from training.utils.rotate import rotate
from world.utils.create_model import UPPER_ARM_LENGTH_M

FOREARM_LENGTH_M: float = 0.3
FEATURE_COUNT = 16


def create_features(observations: np.ndarray) -> torch.Tensor:
    """Show the network where the finger and the target are, seen from the box."""
    joints, boxes, targets = np.split(observations, [2, 5], axis=1)
    elbows, fingers = locate_elbows_and_fingers(joints)
    box_angles = get_box_angles(observations)
    # The box looks the same after half a turn, and so does a doubled angle
    turns = 2 * (targets[:, 2] - boxes[:, 2])
    features = np.column_stack(
        [
            10 * rotate(fingers - boxes[:, :2], -box_angles),
            10 * rotate(targets[:, :2] - boxes[:, :2], -box_angles),
            np.cos(turns),
            np.sin(turns),
            np.cos(box_angles),
            np.sin(box_angles),
            5 * (boxes[:, :2] - [0.35, 0]),
            5 * (fingers - [0.35, 0]),
            5 * (fingers - elbows),
            np.cos(joints[:, 1]),
            np.sin(joints[:, 1]),
        ],
    )
    return torch.as_tensor(features, dtype=torch.float32)


def get_box_angles(observations: np.ndarray) -> np.ndarray:
    """Return the box angles between -90 and 90 degrees."""
    return (observations[:, 4] + np.pi / 2) % np.pi - np.pi / 2


def locate_elbows_and_fingers(joints: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    shoulder, forearm = joints[:, 0], joints.sum(axis=1)
    elbows = UPPER_ARM_LENGTH_M * np.column_stack([np.cos(shoulder), np.sin(shoulder)])
    fingers = elbows + FOREARM_LENGTH_M * np.column_stack(
        [np.cos(forearm), np.sin(forearm)],
    )
    return elbows, fingers
