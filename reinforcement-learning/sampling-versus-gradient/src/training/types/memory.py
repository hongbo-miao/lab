from dataclasses import dataclass

import torch


@dataclass(frozen=True)
class Memory:
    states: torch.Tensor
    actions: torch.Tensor
    next_states: torch.Tensor
