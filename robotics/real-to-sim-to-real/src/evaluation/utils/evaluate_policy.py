from collections.abc import Callable
from pathlib import Path

import torch
from task.push_task import PUSH_STEP_COUNT, PushTask


@torch.inference_mode()
def evaluate_policy(
    policy_path: Path,
    task: PushTask,
    on_step: Callable[[], None] | None = None,
) -> torch.Tensor:
    """Push once on every table, and return how far from the target each puck stops."""
    policy = torch.jit.load(policy_path, map_location=task.world.device)
    observations = task.reset()
    for _ in range(PUSH_STEP_COUNT):
        observations = task.step(policy(observations))
        if on_step is not None:
            on_step()
    return task.wait(on_step)
