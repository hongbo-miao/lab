from typing import Protocol

import torch
from world.types.conditions import Conditions


class World(Protocol):
    """Many tables next to each other, each with a robot arm and a puck."""

    count: int
    device: str
    # (table, 3): shoulder, elbow, wrist
    joint_positions: torch.Tensor
    joint_velocities: torch.Tensor
    # (table, 2): x and y
    puck_positions: torch.Tensor

    def apply_conditions(self, conditions: Conditions) -> None: ...

    def reset(
        self,
        joint_positions: torch.Tensor,
        puck_positions: torch.Tensor,
        puck_velocities: torch.Tensor,
    ) -> None: ...

    def step(self, joint_speeds: torch.Tensor) -> None:
        """Turn the joints at the wanted (table, 3) speeds for one command."""
        ...
