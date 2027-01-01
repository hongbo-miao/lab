import torch


def observe(states: torch.Tensor) -> torch.Tensor:
    """Scale the state for a network, and make a full turn look like no turn."""
    positions, velocities, angles, angular_velocities = states.unbind(-1)
    return torch.stack(
        [
            positions,
            velocities / 3,
            angles.sin(),
            angles.cos(),
            angular_velocities / 5,
        ],
        dim=-1,
    )
