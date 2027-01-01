from dataclasses import dataclass, field

from network.policy_network import PolicyNetwork


@dataclass
class LearningResult:
    method: str
    seconds: float = 0
    environment_step_counts: list[int] = field(default_factory=list)
    success_rates: list[float] = field(default_factory=list)
    policies: list[PolicyNetwork] = field(default_factory=list)
    solved_step_count: int | None = None

    def get_policy_at(self, environment_step_count: int) -> PolicyNetwork:
        """Get the latest policy that used at most this many simulator steps."""
        index = (
            sum(
                count <= environment_step_count
                for count in self.environment_step_counts
            )
            - 1
        )
        return self.policies[max(0, index)]
