import copy
import time
from collections.abc import Iterator

from environment.types.task import Task
from evaluation.types.learning_result import LearningResult
from evaluation.utils.measure_success_rate import measure_success_rate
from network.policy_network import PolicyNetwork

SOLVED_SUCCESS_RATE = 0.99
SOLVED_CHECK_COUNT = 3


def train(
    method: str,
    policy: PolicyNetwork,
    updates: Iterator[int],
    task: Task,
    max_seconds: float,
) -> LearningResult:
    """Learn until 3 checks in a row succeed, or the time is up."""
    result = LearningResult(method)
    while result.seconds < max_seconds:
        start_time = time.perf_counter()
        environment_step_count = next(updates)
        result.seconds += time.perf_counter() - start_time

        result.environment_step_counts.append(environment_step_count)
        result.success_rates.append(measure_success_rate(policy, task))
        result.policies.append(copy.deepcopy(policy))
        recent_rates = result.success_rates[-SOLVED_CHECK_COUNT:]
        if (
            len(recent_rates) == SOLVED_CHECK_COUNT
            and min(recent_rates) >= SOLVED_SUCCESS_RATE
        ):
            result.solved_step_count = result.environment_step_counts[
                -SOLVED_CHECK_COUNT
            ]
            break
    return result
