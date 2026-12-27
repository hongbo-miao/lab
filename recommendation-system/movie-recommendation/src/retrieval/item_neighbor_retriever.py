import torch
from dataset.utils.create_history_matrix import create_history_matrix
from torch import nn


class ItemNeighborRetriever(nn.Module):
    """Recommend movies that are liked by the same people as the movies in the history."""

    def __init__(self, movie_count: int) -> None:
        super().__init__()
        self.register_buffer("similarities", torch.zeros(movie_count, movie_count))

    def fit(self, users: list[torch.Tensor]) -> None:
        likes = create_history_matrix(users, len(self.similarities))
        both_liked_counts = likes.T @ likes
        like_counts = both_liked_counts.diagonal()
        self.similarities = both_liked_counts / torch.outer(
            like_counts,
            like_counts,
        ).sqrt().clamp(min=1)

    def score_movies(self, histories: list[torch.Tensor]) -> torch.Tensor:
        return create_history_matrix(histories, len(self.similarities)) @ (
            self.similarities
        )
