import torch
from retrieval.types.retriever import Retriever


def retrieve_movies(
    retriever: Retriever,
    histories: list[torch.Tensor],
    count: int = 100,
) -> torch.Tensor:
    """Find the movies with the highest scores that are not in the history yet."""
    scores = retriever.score_movies(histories).clone()
    for row, history in zip(scores, histories, strict=True):
        row[history] = -torch.inf
    return scores.topk(count).indices
