import torch
from environment.types.task import Task


def calculate_rewards(
    task: Task,
    states: torch.Tensor,
    actions: torch.Tensor,
) -> torch.Tensor:
    """Give up to 1 for an upright pole, a centered cart and calm movement."""
    positions, _, angles, angular_velocities = states.unbind(-1)
    spin_cost = 0.01 if task == Task.BALANCE else 0.001
    return (
        (1 + angles.cos()) / 2
        - 0.1 * positions**2
        - spin_cost * angular_velocities**2
        - 0.01 * actions.squeeze(-1) ** 2
    )
