from dataclasses import dataclass


@dataclass(frozen=True)
class Conditions:
    """What can be different from practice. The defaults are the practice conditions."""

    min_direction_rad: float = -0.8
    max_direction_rad: float = 0.8
    forearm_length_m: float = 0.3
    box_length_m: float = 0.12
    box_width_m: float = 0.06
    box_mass_kg: float = 0.2
    table_friction: float = 0.4
    position_noise_m: float = 0.0
    angle_noise_rad: float = 0.0
    camera_delay_steps: int = 0
