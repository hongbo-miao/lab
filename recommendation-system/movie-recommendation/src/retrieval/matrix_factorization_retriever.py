import torch
from dataset.utils.create_history_matrix import create_history_matrix
from torch import nn


class MatrixFactorizationRetriever(nn.Module):
    """
    Give each person and each movie a vector, so that their dot product is high for a like.

    Trained with alternating least squares: https://doi.org/10.1109/ICDM.2008.22
    """

    def __init__(
        self,
        movie_count: int,
        dimension: int = 64,
        like_weight: float = 2.0,
        regularization: float = 30.0,
    ) -> None:
        super().__init__()
        self.like_weight = like_weight
        self.regularization = regularization
        self.register_buffer("movie_vectors", torch.zeros(movie_count, dimension))

    def fit(self, users: list[torch.Tensor], iteration_count: int = 10) -> None:
        likes = create_history_matrix(users, len(self.movie_vectors))
        self.movie_vectors = torch.randn_like(self.movie_vectors) * 0.1
        for _ in range(iteration_count):
            user_vectors = self.solve_vectors(likes, self.movie_vectors)
            self.movie_vectors = self.solve_vectors(likes.T, user_vectors)

    def solve_vectors(
        self,
        likes: torch.Tensor,
        other_vectors: torch.Tensor,
    ) -> torch.Tensor:
        """Find the best vectors of one side while the other side stays fixed."""
        shared_matrix = other_vectors.T @ other_vectors
        shared_matrix += self.regularization * torch.eye(len(shared_matrix))
        vectors = []
        for row in likes:
            liked_vectors = other_vectors[row.bool()]
            matrix = shared_matrix + self.like_weight * liked_vectors.T @ liked_vectors
            target = (1 + self.like_weight) * liked_vectors.sum(0)
            vectors.append(torch.linalg.solve(matrix, target))
        return torch.stack(vectors)

    def score_movies(self, histories: list[torch.Tensor]) -> torch.Tensor:
        likes = create_history_matrix(histories, len(self.movie_vectors))
        return self.solve_vectors(likes, self.movie_vectors) @ self.movie_vectors.T
