import torch
from environment.utils.move_cart_pole import move_cart_pole
from network.policy_network import PolicyNetwork


@torch.no_grad()
def play(
    policy: PolicyNetwork,
    start_states: torch.Tensor,
    step_count: int,
) -> torch.Tensor:
    """Return the states of every step, including the start."""
    states = [start_states]
    for _ in range(step_count):
        states.append(move_cart_pole(states[-1], policy(states[-1])))
    return torch.stack(states)
