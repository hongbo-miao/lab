import logging
import time
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from multiprocessing import get_context
from pathlib import Path

import torch
from evaluation.constants import PRACTICE, PRACTICE_EPISODE_COUNT, PRACTICE_SEED
from evaluation.utils.run_episodes import run_episodes
from training.networks.policy_network import PolicyNetwork
from training.types.training_config import TrainingConfig
from training.utils.train_policy import train_policy

logger = logging.getLogger(__name__)

OUTPUT_DIRECTORY = Path("output")


def set_up_process() -> None:
    torch.set_num_threads(1)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )


def train_seed(config: TrainingConfig, output_directory: Path, seed: int) -> None:
    start_time = time.monotonic()

    def check(policy: PolicyNetwork, step_count: int) -> None:
        episodes = run_episodes(
            policy.choose_actions,
            PRACTICE,
            PRACTICE_EPISODE_COUNT,
            PRACTICE_SEED,
        )
        logger.info(
            f"Seed {seed}, {step_count:,} steps, "
            f"{(time.monotonic() - start_time) / 60:.0f} minutes: "
            f"{episodes.successes.mean():.0%} on the target",
        )

    policy = train_policy(config, seed, check)
    torch.save(policy.state_dict(), output_directory / f"ppo-{seed}.pt")


def main(config: TrainingConfig) -> None:
    with ProcessPoolExecutor(
        len(config.seeds),
        mp_context=get_context("spawn"),
        initializer=set_up_process,
    ) as executor:
        list(
            executor.map(
                partial(train_seed, config, OUTPUT_DIRECTORY),
                config.seeds,
            ),
        )


if __name__ == "__main__":
    main(TrainingConfig())
