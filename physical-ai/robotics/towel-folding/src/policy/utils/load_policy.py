from pathlib import Path

import torch
from policy.networks.policy_network import PolicyNetwork
from policy.types.policy_kind import PolicyKind


def load_policy(kind: PolicyKind, path: Path) -> PolicyNetwork:
    network = PolicyNetwork(kind)
    network.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    return network.eval()
