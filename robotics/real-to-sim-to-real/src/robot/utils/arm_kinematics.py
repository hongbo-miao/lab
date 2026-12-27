import torch
from world.constants.scene import LINK_LENGTH_M


def calculate_hand_positions(joint_positions: torch.Tensor) -> torch.Tensor:
    """Return the (arm, 2) position of the hand for (arm, 3) joint angles."""
    shoulder = joint_positions[:, 0]
    forearm = shoulder + joint_positions[:, 1]
    return LINK_LENGTH_M * torch.stack(
        [shoulder.cos() + forearm.cos(), shoulder.sin() + forearm.sin()],
        dim=1,
    )


def calculate_joint_positions(
    hand_positions: torch.Tensor,
    hand_yaws_rad: torch.Tensor,
) -> torch.Tensor:
    """Find the joint angles that put the hand there (inverse kinematics)."""
    distances = hand_positions.norm(dim=1)
    elbow = 2 * torch.arccos((distances / (2 * LINK_LENGTH_M)).clamp(0, 1))
    shoulder = torch.atan2(hand_positions[:, 1], hand_positions[:, 0]) - elbow / 2
    return torch.stack([shoulder, elbow, hand_yaws_rad - shoulder - elbow], dim=1)


def calculate_joint_speeds(
    joint_positions: torch.Tensor,
    hand_velocities: torch.Tensor,
    hand_yaws_rad: torch.Tensor,
    duration_s: float,
) -> torch.Tensor:
    """Find the joint speeds that move the hand at a velocity and turn it to a yaw."""
    targets = calculate_joint_positions(
        calculate_hand_positions(joint_positions) + hand_velocities * duration_s,
        hand_yaws_rad,
    )
    # Take the short way around when an angle jumps from 180 to -180 degrees
    differences = torch.remainder(targets - joint_positions + torch.pi, 2 * torch.pi)
    return (differences - torch.pi) / duration_s
