import json
from pathlib import Path

from stable_baselines3 import PPO
from torch import nn


def save_policy(agent: PPO, output_path: Path) -> None:
    """Save the layers that choose actions in a format that Godot can read."""
    layers = [
        {"weight": layer.weight.tolist(), "bias": layer.bias.tolist()}
        for layer in [*agent.policy.mlp_extractor.policy_net, agent.policy.action_net]
        if isinstance(layer, nn.Linear)
    ]
    output_path.write_text(json.dumps(layers))
