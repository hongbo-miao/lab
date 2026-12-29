import argparse
import logging
from pathlib import Path

from evaluation.utils.record_fold import record_fold
from policy.types.policy_kind import PolicyKind

OUTPUT_DIRECTORY = Path("output")


def main() -> None:
    """Fold one towel with a policy that was saved by the last training."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--seed",
        type=int,
        default=3000,
        help="Each seed is a different place for the towel",
    )
    parser.add_argument(
        "--kind",
        type=PolicyKind,
        choices=list(PolicyKind),
        default=PolicyKind.FLOW_MATCHING,
    )
    arguments = parser.parse_args()
    record_fold(
        arguments.seed,
        arguments.kind,
        OUTPUT_DIRECTORY / f"{arguments.kind}.pt",
        OUTPUT_DIRECTORY / "fold.mp4",
    )


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    main()
