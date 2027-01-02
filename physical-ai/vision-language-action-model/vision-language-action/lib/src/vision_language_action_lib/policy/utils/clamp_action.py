import torch
from torch import Tensor

# dx, dy, dz (m/s), droll, dpitch, dyaw (rad/s). Must cover the training demonstrations
ACTION_MINIMUM = (-2.0, -2.0, -5.0, -2.0, -2.0, -2.0)
ACTION_MAXIMUM = (2.0, 2.0, 8.0, 2.0, 2.0, 2.0)


def clamp_action(action: Tensor) -> Tensor:
    return torch.clamp(
        action,
        min=action.new_tensor(ACTION_MINIMUM),
        max=action.new_tensor(ACTION_MAXIMUM),
    )
