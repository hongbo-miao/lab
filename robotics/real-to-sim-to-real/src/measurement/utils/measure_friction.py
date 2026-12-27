from dataclasses import replace
from math import isqrt

import numpy as np
import torch
from measurement.types.slide import Slide
from world.constants.scene import COMMANDS_PER_SECOND
from world.types.world import World
from world.utils.create_conditions import repeat_conditions

FRICTION_RANGE = (0.02, 1.0)
ROUND_COUNT = 3


def measure_friction(slide: Slide, world: World) -> float:
    """Slide pucks with many frictions at once, and find the one that moves like in the video."""
    side = isqrt(world.count)
    first_speed = float(slide.distances_m[1] / slide.times_s[1])
    friction_range = FRICTION_RANGE
    speed_range = (0.8 * first_speed, 1.2 * first_speed)
    friction = 0.0
    for _ in range(ROUND_COUNT):
        # Every table gets another pair of friction and start speed
        frictions, speeds = torch.meshgrid(
            torch.linspace(*friction_range, side),
            torch.linspace(*speed_range, side),
            indexing="ij",
        )
        distances_m = simulate_slides(
            fill(frictions.flatten(), world.count),
            fill(speeds.flatten(), world.count),
            slide.times_s,
            world,
        )
        errors = np.mean((distances_m - slide.distances_m) ** 2, axis=1)
        best = int(np.argmin(errors[: side**2]))
        friction = float(frictions.flatten()[best])
        # Look closer around the best pair in the next round
        friction_range = narrow(friction_range, friction, side)
        speed_range = narrow(speed_range, float(speeds.flatten()[best]), side)
    return friction


def fill(values: torch.Tensor, count: int) -> torch.Tensor:
    """Repeat the last value until there is one for each table."""
    return torch.cat([values, values[-1:].repeat(count - len(values))])


def narrow(
    value_range: tuple[float, float],
    center: float,
    side: int,
) -> tuple[float, float]:
    reach = 2 * (value_range[1] - value_range[0]) / (side - 1)
    return max(center - reach, FRICTION_RANGE[0]), center + reach


def simulate_slides(
    frictions: torch.Tensor,
    speeds_m_per_s: torch.Tensor,
    times_s: np.ndarray,
    world: World,
) -> np.ndarray:
    """Return how far the puck on each table has moved at each time."""
    device = world.device
    conditions = repeat_conditions(world.count, friction=0.0)
    world.apply_conditions(replace(conditions, friction=frictions))
    # The arm points away from the puck
    joint_positions = torch.tensor([torch.pi, 0, 0], device=device)
    starts = torch.zeros((world.count, 2), device=device)
    velocities = torch.zeros_like(starts)
    velocities[:, 0] = speeds_m_per_s.to(device)
    world.reset(joint_positions.repeat(world.count, 1), starts, velocities)

    step_count = int(np.ceil(times_s[-1] * COMMANDS_PER_SECOND))
    distances_m = [torch.zeros(world.count, device=device)]
    for _ in range(step_count):
        world.step(torch.zeros((world.count, 3), device=device))
        distances_m.append(world.puck_positions[:, 0].clone())
    step_times_s = np.arange(step_count + 1) / COMMANDS_PER_SECOND
    table_distances_m = torch.stack(distances_m, dim=1).cpu().numpy()
    return np.stack(
        [np.interp(times_s, step_times_s, row) for row in table_distances_m],
    )
