import torch
from environment.types.task import Task
from environment.utils.create_start_states import create_start_states
from environment.utils.is_failed import MAX_POSITION, is_failed
from evaluation.utils.play import play
from network.policy_network import PolicyNetwork

START_COUNT = 200
STEP_COUNT = 200
LAST_SECOND = 25


def measure_success_rate(policy: PolicyNetwork, task: Task) -> float:
    """Play for 8 seconds. The pole must be upright for the whole last second."""
    with torch.random.fork_rng():
        torch.manual_seed(12345)
        start_states = create_start_states(task, START_COUNT)
    states = play(policy, start_states, STEP_COUNT)
    is_upright = states[-LAST_SECOND:, :, 2].cos() > 0.95
    is_on_track = states[-LAST_SECOND:, :, 0].abs() < MAX_POSITION
    has_failed = is_failed(task, states.flatten(0, 1)).view(states.shape[:2])
    is_success = (is_upright & is_on_track).all(dim=0) & ~has_failed.any(dim=0)
    return is_success.float().mean().item()
