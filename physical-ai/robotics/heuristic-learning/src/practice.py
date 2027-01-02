import argparse
import logging

from evaluation.constants import PRACTICE, PRACTICE_EPISODE_COUNT, PRACTICE_SEED
from evaluation.utils.describe_failures import describe_failures
from evaluation.utils.run_episodes import run_episodes
from program.utils.create_program_policy import create_program_policy
from program.utils.load_versions import load_versions

logger = logging.getLogger(__name__)


def main(version: int | None, episode_count: int) -> None:
    """Run one version of the program, and show what the agent sees after a round."""
    versions = load_versions()
    episodes = run_episodes(
        create_program_policy(versions[version or max(versions)].choose_speeds),
        PRACTICE,
        PRACTICE_EPISODE_COUNT,
        PRACTICE_SEED,
    )
    logger.info(describe_failures(episodes, episode_count))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", type=int, help="the latest one by default")
    parser.add_argument("--episodes", type=int, default=3, help="failures to show")
    arguments = parser.parse_args()
    main(arguments.version, arguments.episodes)
