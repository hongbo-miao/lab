from dataclasses import dataclass


@dataclass(frozen=True)
class RecommendationMetrics:
    hit_rate_at_10: float
    ndcg_at_10: float
    hit_rate_at_100: float
