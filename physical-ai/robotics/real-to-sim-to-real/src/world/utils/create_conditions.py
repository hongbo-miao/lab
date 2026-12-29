import torch
from world.types.conditions import Conditions


def repeat_conditions(
    count: int,
    friction: float,
    puck_mass_kg: float = 0.15,
    motor_gain: float = 20.0,
    camera_noise_m: float = 0.0,
    camera_delay_steps: int = 0,
) -> Conditions:
    """Make all tables the same. By default the motors are strong and the camera is perfect."""
    return Conditions(
        friction=torch.full((count,), friction),
        puck_mass_kg=torch.full((count,), puck_mass_kg),
        motor_gain=torch.full((count,), motor_gain),
        camera_noise_m=torch.full((count,), camera_noise_m),
        camera_delay_steps=torch.full((count,), camera_delay_steps),
    )


def randomize_conditions(
    count: int,
    friction_range: tuple[float, float],
) -> Conditions:
    """Make every table a bit different, so that the policy can't rely on one exact simulator."""

    def sample(low: float, high: float) -> torch.Tensor:
        return torch.empty(count).uniform_(low, high)

    return Conditions(
        friction=sample(*friction_range),
        puck_mass_kg=sample(0.1, 0.25),
        motor_gain=sample(6, 25),
        camera_noise_m=sample(0, 0.005),
        camera_delay_steps=torch.randint(0, 3, (count,)),
    )
