import numpy as np
from world.constants.scene import LINK_LENGTH_M


def calculate_hand_positions(joint_positions: np.ndarray) -> np.ndarray:
    """Return the (arm, 2) position of the hand for (arm, 3) joint angles."""
    shoulder = joint_positions[:, 0]
    forearm = shoulder + joint_positions[:, 1]
    return LINK_LENGTH_M * np.stack(
        [np.cos(shoulder) + np.cos(forearm), np.sin(shoulder) + np.sin(forearm)],
        axis=1,
    )


def calculate_joint_positions(
    hand_positions: np.ndarray,
    hand_yaws_rad: np.ndarray,
) -> np.ndarray:
    """Find the joint angles that put the hand there (inverse kinematics)."""
    distances = np.linalg.norm(hand_positions, axis=1)
    elbow = 2 * np.arccos(np.clip(distances / (2 * LINK_LENGTH_M), 0, 1))
    shoulder = np.arctan2(hand_positions[:, 1], hand_positions[:, 0]) - elbow / 2
    return np.stack([shoulder, elbow, hand_yaws_rad - shoulder - elbow], axis=1)


def calculate_joint_speeds(
    joint_positions: np.ndarray,
    hand_velocities: np.ndarray,
    hand_yaws_rad: np.ndarray,
    duration_s: float,
) -> np.ndarray:
    """Find the joint speeds that move the hand at a velocity and turn it to a yaw."""
    targets = calculate_joint_positions(
        calculate_hand_positions(joint_positions) + hand_velocities * duration_s,
        hand_yaws_rad,
    )
    return (targets - joint_positions) / duration_s
