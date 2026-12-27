import numpy as np
import torch
from demonstration.types.demonstration import Demonstration
from policy.networks.policy_network import CHUNK_LENGTH
from policy.types.policy_kind import PolicyKind
from policy.types.training_config import TrainingConfig
from policy.utils.train_policy import train_policy
from simulation.towel_simulation import COMMAND_SIZE

STEP_COUNT = 4


def create_demonstration(command_value: float) -> Demonstration:
    return Demonstration(
        images=np.zeros((STEP_COUNT, 16, 16, 3), dtype=np.uint8),
        gripper_states=np.zeros((STEP_COUNT, COMMAND_SIZE), dtype=np.float32),
        commands=np.full((STEP_COUNT, COMMAND_SIZE), command_value, dtype=np.float32),
    )


def predict_values(kind: PolicyKind) -> torch.Tensor:
    """Train on people who go left (-1) or right (1) in the same situation, and ask 32 times."""
    policy = train_policy(
        kind,
        [create_demonstration(-1), create_demonstration(1)],
        TrainingConfig(step_count=300, batch_size=64),
        torch.device("cpu"),
    )
    noise = torch.randn(
        (32, CHUNK_LENGTH, COMMAND_SIZE),
        generator=torch.Generator().manual_seed(0),
    )
    commands = policy.predict_commands(
        torch.zeros(32, 3, 16, 16),
        torch.zeros(32, COMMAND_SIZE),
        noise,
    )
    return commands.mean(dim=(1, 2))


class TestTrainPolicy:
    def test_regression_goes_to_the_middle(self) -> None:
        assert predict_values(PolicyKind.REGRESSION).abs().max() < 0.3

    def test_flow_matching_picks_a_side(self) -> None:
        values = predict_values(PolicyKind.FLOW_MATCHING)

        assert (values.abs() > 0.7).float().mean() > 0.9
        assert values.min() < 0 < values.max()
