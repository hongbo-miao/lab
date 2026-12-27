import torch
from torch.nn import functional


@torch.inference_mode()
def diversify_movies(
    movies: torch.Tensor,
    scores: torch.Tensor,
    movie_vectors: torch.Tensor,
    count: int = 10,
    diversity: float = 0.3,
) -> torch.Tensor:
    """
    Pick movies one by one, and prefer those unlike the ones already picked.

    This is Maximal Marginal Relevance: https://doi.org/10.1145/290941.291025
    """
    vectors = functional.normalize(movie_vectors[movies], dim=-1)
    similarities = vectors @ vectors.T
    relevances = scores.softmax(0) / scores.softmax(0).max()
    highest_similarities = torch.zeros(len(movies))
    is_picked = torch.zeros(len(movies), dtype=torch.bool)
    picks = []
    for _ in range(count):
        values = (1 - diversity) * relevances - diversity * highest_similarities
        pick = int(values.masked_fill(is_picked, -torch.inf).argmax())
        picks.append(pick)
        is_picked[pick] = True
        highest_similarities = highest_similarities.maximum(similarities[pick])
    return movies[picks]
