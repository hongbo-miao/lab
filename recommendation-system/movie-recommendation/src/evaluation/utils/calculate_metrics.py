import torch
from evaluation.types.recommendation_metrics import RecommendationMetrics


def calculate_metrics(
    recommendations: torch.Tensor,
    next_movies: torch.Tensor,
) -> RecommendationMetrics:
    """Compare the ordered recommendations of each example with its real next movie."""
    hits = (recommendations == next_movies[:, None]).float()
    # A hit is worth 1 at the first place, 0.63 at the second and 0.29 at the tenth
    discounts = 1 / torch.arange(2, 12).log2()
    return RecommendationMetrics(
        hit_rate_at_10=hits[:, :10].sum(1).mean().item(),
        ndcg_at_10=(hits[:, :10] @ discounts).mean().item(),
        hit_rate_at_100=hits[:, :100].sum(1).mean().item(),
    )
