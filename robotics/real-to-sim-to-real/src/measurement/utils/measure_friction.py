import numpy as np
from measurement.types.slide import Slide
from scipy.optimize import minimize
from world.constants.scene import COMMANDS_PER_SECOND
from world.mujoco_world import MujocoWorld
from world.types.physics import Physics

FIRST_GUESS = 0.3


def measure_friction(slide: Slide) -> float:
    """Try frictions in MuJoCo until the simulated puck moves like the one in the video."""

    def calculate_error(parameters: np.ndarray) -> float:
        friction, speed_m_per_s = parameters
        simulated = simulate_slide(friction, speed_m_per_s, slide.times_s)
        return float(np.mean((simulated - slide.distances_m) ** 2))

    first_speed = slide.distances_m[1] / slide.times_s[1]
    result = minimize(
        calculate_error,
        [FIRST_GUESS, first_speed],
        method="Nelder-Mead",
        bounds=[(0.01, 2), (0, None)],
    )
    return float(result.x[0])


def simulate_slide(
    friction: float,
    speed_m_per_s: float,
    times_s: np.ndarray,
) -> np.ndarray:
    """Return how far a puck with this friction and start speed has moved at each time."""
    step_count = int(np.ceil(times_s[-1] * COMMANDS_PER_SECOND))
    distances_m = np.zeros(step_count + 1)
    with MujocoWorld([Physics(friction)], thread_count=0) as world:
        # The arm points away from the puck
        world.reset(
            np.array([[np.pi, 0, 0]]),
            np.zeros((1, 2)),
            np.array([[speed_m_per_s, 0]]),
        )
        for step in range(1, step_count + 1):
            world.step(np.zeros((1, 3)))
            distances_m[step] = world.puck_positions[0, 0]
    return np.interp(
        times_s,
        np.arange(step_count + 1) / COMMANDS_PER_SECOND,
        distances_m,
    )
