from collections.abc import Callable
from pathlib import Path

import numpy as np
import torch
from evaluation.types.fold_score import FoldScore
from evaluation.utils.score_fold import score_fold
from policy.networks.policy_network import CHUNK_LENGTH
from policy.types.policy_kind import PolicyKind
from policy.utils.load_policy import load_policy
from simulation.towel_simulation import COMMAND_SIZE, TowelSimulation
from simulation.types.towel_placement import TowelPlacement

MAX_STEP_COUNT = 72
# Look again after half of the plan
STEPS_PER_PLAN = CHUNK_LENGTH // 2


def fold_towel(
    seed: int,
    kind: PolicyKind,
    policy_path: Path,
    on_step: Callable[[TowelSimulation], None] | None = None,
) -> FoldScore:
    """Let a trained policy fold one towel: look, plan 1.6 seconds, do 0.8 seconds, repeat."""
    torch.set_num_threads(1)
    policy = load_policy(kind, policy_path)
    noise_generator = torch.Generator().manual_seed(seed)
    simulation = TowelSimulation(TowelPlacement.sample(np.random.default_rng(seed)))
    for _ in range(MAX_STEP_COUNT // STEPS_PER_PLAN):
        observation = simulation.observe()
        commands = policy.predict_commands(
            torch.from_numpy(observation.image).permute(2, 0, 1)[None].float() / 255,
            torch.from_numpy(observation.gripper_state)[None],
            torch.randn((1, CHUNK_LENGTH, COMMAND_SIZE), generator=noise_generator),
        )[0]
        for command in commands[:STEPS_PER_PLAN].double().numpy():
            simulation.step(command)
            if on_step is not None:
                on_step(simulation)
    simulation.close()
    return score_fold(simulation.get_towel_vertices())
