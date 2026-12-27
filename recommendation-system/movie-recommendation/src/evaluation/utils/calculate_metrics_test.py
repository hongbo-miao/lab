import pytest
import torch
from evaluation.utils.calculate_metrics import calculate_metrics


class TestCalculateMetrics:
    def test_rewards_a_hit_more_near_the_top(self) -> None:
        recommendations = torch.arange(100).repeat(3, 1)

        metrics = calculate_metrics(recommendations, torch.tensor([0, 1, 50]))

        assert metrics.hit_rate_at_10 == pytest.approx(2 / 3)
        assert metrics.ndcg_at_10 == pytest.approx((1 + 0.6309) / 3, abs=1e-4)
        assert metrics.hit_rate_at_100 == 1
