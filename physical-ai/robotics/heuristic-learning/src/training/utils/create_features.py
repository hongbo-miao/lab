import numpy as np
import torch
from world.utils.create_model import UPPER_ARM_LENGTH_M

FOREARM_LENGTH_M = 0.3
FEATURE_COUNT = 20


def create_features(observations: np.ndarray) -> torch.Tensor:
    """Give the network the same facts as the program: where the finger is, and how to get there."""
    shoulder, elbow = observations[:, 0], observations[:, 1]
    boxes, targets = observations[:, 2:5], observations[:, 5:8]
    forearm = shoulder + elbow
    fingers = np.column_stack(
        [
            UPPER_ARM_LENGTH_M * np.cos(shoulder) + FOREARM_LENGTH_M * np.cos(forearm),
            UPPER_ARM_LENGTH_M * np.sin(shoulder) + FOREARM_LENGTH_M * np.sin(forearm),
        ],
    )
    # Doubling an angle makes a box look the same after half a turn
    box_angles, turns = 2 * boxes[:, 2], 2 * (targets[:, 2] - boxes[:, 2])
    features = np.column_stack(
        [
            np.cos(shoulder),
            np.sin(shoulder),
            np.cos(forearm),
            np.sin(forearm),
            np.cos(elbow),
            np.sin(elbow),
            5 * (fingers - [0.35, 0]),
            5 * (boxes[:, :2] - [0.35, 0]),
            np.cos(box_angles),
            np.sin(box_angles),
            10 * (boxes[:, :2] - fingers),
            10 * (targets[:, :2] - boxes[:, :2]),
            np.cos(turns),
            np.sin(turns),
            5 * (targets[:, :2] - [0.35, 0]),
        ],
    )
    return torch.as_tensor(features, dtype=torch.float32)
