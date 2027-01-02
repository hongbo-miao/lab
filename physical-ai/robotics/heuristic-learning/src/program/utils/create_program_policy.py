from collections.abc import Callable

import numpy as np
from world.types.observation import Observation


def create_program_policy(
    choose_speeds: Callable[[Observation], tuple[float, float]],
) -> Callable[[np.ndarray], np.ndarray]:
    """Run the program for one robot at a time, as it would on a real one."""

    def choose_actions(observations: np.ndarray) -> np.ndarray:
        return np.array(
            [choose_speeds(Observation(*seen)) for seen in observations.tolist()],
        )

    return choose_actions
