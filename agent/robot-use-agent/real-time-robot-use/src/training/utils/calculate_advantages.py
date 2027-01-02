import statistics


def calculate_advantages(successes: list[bool]) -> list[float]:
    """Compare every try with the other tries at the same task."""
    rewards = [float(success) for success in successes]
    average = statistics.mean(rewards)
    spread = statistics.pstdev(rewards)
    if spread == 0:
        return [0.0] * len(rewards)
    return [(reward - average) / spread for reward in rewards]
