from dataclasses import dataclass


@dataclass(frozen=True)
class Physics:
    # Between the puck and the table
    friction: float
    puck_mass_kg: float = 0.15
    # How hard the motors correct a wrong speed, in N m s / rad
    motor_gain: float = 20.0
