from dataclasses import dataclass

import torch
from dataset.types.movie import Movie


@dataclass(frozen=True)
class MovieDataset:
    """Each user is the list of movies they liked, oldest first."""

    movies: list[Movie]
    training_users: list[torch.Tensor]
    validation_users: list[torch.Tensor]
    test_users: list[torch.Tensor]
