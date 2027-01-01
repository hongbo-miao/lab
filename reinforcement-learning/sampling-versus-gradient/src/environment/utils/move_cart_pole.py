import torch

GRAVITY = 9.8
CART_MASS = 1.0
POLE_MASS = 0.1
POLE_HALF_LENGTH = 0.5
MAX_FORCE = 10.0
TIME_STEP = 0.02
PHYSICS_STEPS_PER_ACTION = 2


def move_cart_pole(states: torch.Tensor, actions: torch.Tensor) -> torch.Tensor:
    """Apply a push between -1 and 1 for 0.04 seconds. An angle of 0 is upright."""
    positions, velocities, angles, angular_velocities = states.unbind(-1)
    forces = MAX_FORCE * actions.squeeze(-1)
    total_mass = CART_MASS + POLE_MASS
    for _ in range(PHYSICS_STEPS_PER_ACTION):
        sin, cos = angles.sin(), angles.cos()
        push = (
            forces + POLE_MASS * POLE_HALF_LENGTH * angular_velocities**2 * sin
        ) / total_mass
        angular_accelerations = (GRAVITY * sin - cos * push) / (
            POLE_HALF_LENGTH * (4 / 3 - POLE_MASS * cos**2 / total_mass)
        )
        accelerations = (
            push
            - POLE_MASS * POLE_HALF_LENGTH * angular_accelerations * cos / total_mass
        )
        velocities = velocities + TIME_STEP * accelerations
        angular_velocities = angular_velocities + TIME_STEP * angular_accelerations
        positions = positions + TIME_STEP * velocities
        angles = angles + TIME_STEP * angular_velocities
    return torch.stack([positions, velocities, angles, angular_velocities], dim=-1)
