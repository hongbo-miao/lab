from dataclasses import dataclass

import torch


@dataclass(frozen=True)
class Conditions:
    """What is different from table to table, one value for each of them. The robot is not told."""

    # Between the puck and the table
    friction: torch.Tensor
    puck_mass_kg: torch.Tensor
    # How hard the motors correct a wrong speed, in N m s / rad
    motor_gain: torch.Tensor
    # The robot sees a slightly wrong and slightly old position of the puck
    camera_noise_m: torch.Tensor
    camera_delay_steps: torch.Tensor
