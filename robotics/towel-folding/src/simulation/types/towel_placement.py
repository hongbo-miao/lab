from dataclasses import dataclass
from typing import Self

import numpy as np

MAX_OFFSET_M = 0.04
MAX_YAW_RAD = np.radians(20)


@dataclass(frozen=True)
class TowelPlacement:
    offset_x_m: float
    offset_y_m: float
    yaw_rad: float

    @classmethod
    def sample(cls, random_generator: np.random.Generator) -> Self:
        return cls(
            offset_x_m=random_generator.uniform(-MAX_OFFSET_M, MAX_OFFSET_M),
            offset_y_m=random_generator.uniform(-MAX_OFFSET_M, MAX_OFFSET_M),
            yaw_rad=random_generator.uniform(-MAX_YAW_RAD, MAX_YAW_RAD),
        )
