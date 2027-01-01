import math

import torch
from environment.types.task import Task

MAX_START_ANGLE = 0.35


def create_start_states(task: Task, count: int) -> torch.Tensor:
    states = 0.1 * torch.randn(count, 4)
    if task == Task.BALANCE:
        states[:, 2] = MAX_START_ANGLE * (2 * torch.rand(count) - 1)
    else:
        states[:, 2] += math.pi
    return states
