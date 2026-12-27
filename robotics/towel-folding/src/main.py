import logging
from pathlib import Path

import torch
from demonstration.utils.create_demonstrations import create_demonstrations
from evaluation.utils.evaluate_policy import evaluate_policy
from evaluation.utils.record_fold import record_fold
from policy.types.policy_kind import PolicyKind
from policy.types.training_config import TrainingConfig
from policy.utils.get_device import get_device
from policy.utils.train_policy import train_policy

logger = logging.getLogger(__name__)

OUTPUT_DIRECTORY = Path("output")
# Each seed is a different place for the towel, so the test places are new to the policy
TRAINING_SEEDS = range(1000, 1200)
TEST_SEEDS = range(3000, 3050)


def main() -> None:
    OUTPUT_DIRECTORY.mkdir(exist_ok=True)
    demonstrations = create_demonstrations(
        TRAINING_SEEDS,
        OUTPUT_DIRECTORY / "demonstrations.npz",
    )
    device = get_device()
    for kind in PolicyKind:
        logger.info(f"Training the {kind} policy with device {device}")
        policy = train_policy(kind, demonstrations, TrainingConfig(), device)
        policy_path = OUTPUT_DIRECTORY / f"{kind}.pt"
        torch.save(policy.state_dict(), policy_path)
        evaluate_policy(TEST_SEEDS, kind, policy_path)
        record_fold(
            TEST_SEEDS[0],
            kind,
            policy_path,
            OUTPUT_DIRECTORY / f"{kind}.mp4",
        )


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    main()
