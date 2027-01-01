import torch
from environment.types.task import Task

MAX_ANGLE = 0.8
MAX_POSITION = 2.4


def is_failed(task: Task, states: torch.Tensor) -> torch.Tensor:
    """When balancing, an episode ends once the pole falls or the cart leaves the track."""
    if task == Task.SWING_UP:
        return torch.zeros(len(states), dtype=torch.bool)
    return (states[:, 2].abs() > MAX_ANGLE) | (states[:, 0].abs() > MAX_POSITION)
