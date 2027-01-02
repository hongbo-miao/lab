from training.utils.calculate_advantages import calculate_advantages


class TestCalculateAdvantages:
    def test_rewards_what_worked_and_punishes_what_failed(self) -> None:
        assert calculate_advantages([True, False]) == [1.0, -1.0]

    def test_counts_a_rare_success_more(self) -> None:
        advantages = calculate_advantages([True, False, False, False])
        assert advantages[0] > 1.5
        assert abs(sum(advantages)) < 1e-9

    def test_learns_nothing_when_all_tries_end_the_same(self) -> None:
        assert calculate_advantages([True, True]) == [0.0, 0.0]
        assert calculate_advantages([False, False]) == [0.0, 0.0]
