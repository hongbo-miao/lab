import logging
from pathlib import Path
from unittest.mock import patch

import torch
from evaluation.constants import (
    PRACTICE,
    PRACTICE_EPISODE_COUNT,
    PRACTICE_SEED,
    TEST_EPISODE_COUNT,
    TEST_SEED,
    UNSEEN_CONDITIONS,
)
from evaluation.types.scene import Scene
from evaluation.utils.run_episodes import run_episodes
from evaluation.utils.save_video import save_video
from program.utils.create_program_policy import create_program_policy
from program.utils.load_versions import load_versions
from training.networks.policy_network import load_policy
from training.utils import create_features
from world.types.conditions import Conditions

logger = logging.getLogger(__name__)

OUTPUT_DIRECTORY = Path("output")
VIDEO_VERSIONS = (1, 3, 8)
VIDEO_EPISODES = (5, 24)


def main() -> None:
    torch.set_num_threads(1)
    versions = load_versions()
    practice_runs = {}
    for number, program in versions.items():
        episodes = run_episodes(
            create_program_policy(program.choose_speeds),
            PRACTICE,
            PRACTICE_EPISODE_COUNT,
            PRACTICE_SEED,
        )
        practice_runs[number] = episodes
        logger.info(
            f"Version {number}: {episodes.successes.sum()} of {PRACTICE_EPISODE_COUNT}",
        )

    program = versions[max(versions)]
    policies = {"Program": create_program_policy(program.choose_speeds)} | {
        f"PPO, seed {path.stem.removeprefix('ppo-')}": load_policy(path).choose_actions
        for path in sorted(OUTPUT_DIRECTORY.glob("ppo-*.pt"))
    }

    def log_test(name: str, conditions: Conditions) -> None:
        results = {
            policy_name: run_episodes(
                choose_actions,
                conditions,
                TEST_EPISODE_COUNT,
                TEST_SEED,
            ).successes.mean()
            for policy_name, choose_actions in policies.items()
        }
        summary = ", ".join(f"{key} {rate:.1%}" for key, rate in results.items())
        logger.info(f"{name}: {summary}")

    for name, conditions in {"Same as practice": PRACTICE, **UNSEEN_CONDITIONS}.items():
        log_test(name, conditions)
    # Change one number in the program, and in what the network gets to see
    longer = UNSEEN_CONDITIONS["Longer forearm"]
    with (
        patch.object(program, "FOREARM_M", longer.forearm_length_m),
        patch.object(create_features, "FOREARM_LENGTH_M", longer.forearm_length_m),
    ):
        log_test("Longer forearm, and told its length", longer)

    save_video(
        [
            Scene(
                f"Practice table {episode + 1}",
                {
                    f"Version {number}": practice_runs[number]
                    for number in VIDEO_VERSIONS
                },
                episode,
            )
            for episode in VIDEO_EPISODES
        ],
        OUTPUT_DIRECTORY / "versions.gif",
    )
    logger.info(f"Saved the video in {OUTPUT_DIRECTORY}")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    main()
