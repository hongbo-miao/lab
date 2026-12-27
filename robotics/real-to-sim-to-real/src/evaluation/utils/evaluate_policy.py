from collections.abc import Callable

import numpy as np
from policy.networks.push_policy import PushPolicy
from task.push_task import PUSH_STEP_COUNT, PushTask


def evaluate_policy(
    policy: PushPolicy,
    task: PushTask,
    on_step: Callable[[], None] | None = None,
) -> np.ndarray:
    """Push once on every table, and return how far from the target each puck stops."""
    observations = task.reset()
    for _ in range(PUSH_STEP_COUNT):
        observations = task.step(policy.act(observations))
        if on_step is not None:
            on_step()
    return task.wait(on_step)
