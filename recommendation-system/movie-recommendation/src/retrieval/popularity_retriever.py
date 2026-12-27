import torch
from dataset.utils.create_history_matrix import create_history_matrix
from torch import nn


class PopularityRetriever(nn.Module):
    """Recommend what most people like, the same list for everyone."""

    def __init__(self, movie_count: int) -> None:
        super().__init__()
        self.register_buffer("like_counts", torch.zeros(movie_count))

    def fit(self, users: list[torch.Tensor]) -> None:
        self.like_counts = create_history_matrix(users, len(self.like_counts)).sum(0)

    def score_movies(self, histories: list[torch.Tensor]) -> torch.Tensor:
        return self.like_counts.log1p().expand(len(histories), -1)
