import numpy as np
from task.types.camera import Camera
from task.types.conditions import Conditions
from world.types.physics import Physics


def randomize_conditions(
    friction_range: tuple[float, float],
    count: int,
    random_generator: np.random.Generator,
) -> list[Conditions]:
    """Make every table a bit different, so that the policy can't rely on one exact simulator."""
    return [
        Conditions(
            Physics(
                friction=random_generator.uniform(*friction_range),
                puck_mass_kg=random_generator.uniform(0.1, 0.25),
                motor_gain=random_generator.uniform(6, 25),
            ),
            Camera(
                noise_m=random_generator.uniform(0, 0.005),
                delay_steps=int(random_generator.integers(0, 3)),
            ),
        )
        for _ in range(count)
    ]
