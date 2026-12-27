import torch


def create_history_matrix(
    histories: list[torch.Tensor],
    movie_count: int,
) -> torch.Tensor:
    """Create one row per person, with a 1 for each movie they liked."""
    matrix = torch.zeros(len(histories), movie_count)
    for row, history in zip(matrix, histories, strict=True):
        row[history] = 1
    return matrix
