import logging
from pathlib import Path

import numpy as np
from evaluation.types.fold_score import FoldScore
from evaluation.utils.fold_towel import fold_towel
from policy.types.policy_kind import PolicyKind
from shared.utils.run_in_processes import run_in_processes

logger = logging.getLogger(__name__)


def evaluate_policy(
    seeds: range,
    kind: PolicyKind,
    policy_path: Path,
) -> list[FoldScore]:
    """Fold towels that lie in places that the policy has never seen."""
    scores = [
        score
        for _, score in sorted(
            run_in_processes(fold_towel, [(seed, kind, policy_path) for seed in seeds]),
        )
    ]
    logger.info(
        f"{kind}: folded {sum(score.is_folded for score in scores)} of {len(scores)} towels, "
        f"median corner gap {np.median([score.corner_gap_m for score in scores]) * 100:.1f} cm",
    )
    return scores
