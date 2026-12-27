import torch
from dataset.types.next_movie_example import NextMovieExample


def create_next_movie_examples(
    users: list[torch.Tensor],
    count_per_user: int = 10,
) -> list[NextMovieExample]:
    """Hide each of the last movies in turn and keep only what came before it."""
    return [
        NextMovieExample(history=user[:position], next_movie=int(user[position]))
        for user in users
        for position in range(max(1, len(user) - count_per_user), len(user))
    ]
