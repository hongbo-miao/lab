from typing import Protocol

import numpy as np


class World(Protocol):
    """Several tables next to each other, each with a robot arm and a puck."""

    count: int
    # (table, 3): shoulder, elbow, wrist
    joint_positions: np.ndarray
    joint_velocities: np.ndarray
    # (table, 2): x and y
    puck_positions: np.ndarray

    def reset(
        self,
        joint_positions: np.ndarray,
        puck_positions: np.ndarray,
        puck_velocities: np.ndarray,
    ) -> None: ...

    def step(self, joint_speeds: np.ndarray) -> None:
        """Turn the joints at the wanted (table, 3) speeds for one command."""
        ...
