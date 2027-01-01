import torch
from environment.types.task import Task
from environment.utils.create_start_states import create_start_states
from evaluation.utils.play import play
from network.policy_network import PolicyNetwork
from network.world_model import WorldModel


@torch.no_grad()
def measure_world_model_error(
    world_model: WorldModel,
    policy: PolicyNetwork,
    task: Task,
    step_count: int,
) -> float:
    """Return how many degrees the pole in the world model is off after some steps."""
    states = create_start_states(task, 200)
    simulator_states = play(policy, states, step_count)[-1]
    for _ in range(step_count):
        states = world_model(states, policy(states))
    return torch.rad2deg((states - simulator_states)[:, 2].abs().median()).item()
