from dataclasses import dataclass

import torch


@dataclass(frozen=True)
class NextMovieExample:
    history: torch.Tensor
    next_movie: int
