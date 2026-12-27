from dataclasses import dataclass


@dataclass(frozen=True)
class Camera:
    """What the robot knows about the puck: a slightly wrong and slightly old position."""

    noise_m: float = 0.0
    delay_steps: int = 0
