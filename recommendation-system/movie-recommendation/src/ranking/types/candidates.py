from dataclasses import dataclass

import torch


@dataclass(frozen=True)
class Candidates:
    """The movies that survived retrieval, with the clues to rank them."""

    movies: torch.Tensor
    features: torch.Tensor
