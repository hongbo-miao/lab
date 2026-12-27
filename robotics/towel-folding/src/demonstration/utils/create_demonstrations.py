import logging
from pathlib import Path

import numpy as np
from demonstration.types.demonstration import Demonstration
from demonstration.utils.record_demonstration import record_demonstration
from shared.utils.run_in_processes import run_in_processes

logger = logging.getLogger(__name__)


def create_demonstrations(seeds: range, path: Path) -> list[Demonstration]:
    """Record one demonstration per seed, or load them if they were recorded before."""
    if path.exists():
        with np.load(path) as file:
            arrays = [file["images"], file["gripper_states"], file["commands"]]
        logger.info(f"Loaded {len(arrays[0])} demonstrations from {path}")
        return [Demonstration(*parts) for parts in zip(*arrays, strict=True)]

    recorded: dict[int, Demonstration] = {}
    for count, (index, demonstration) in enumerate(
        run_in_processes(record_demonstration, [(seed,) for seed in seeds]),
        start=1,
    ):
        if demonstration is not None:
            recorded[index] = demonstration
        if count % 20 == 0:
            logger.info(f"Recorded {count} of {len(seeds)} demonstrations")
    demonstrations = [recorded[index] for index in sorted(recorded)]
    logger.info(f"Kept {len(demonstrations)} successful demonstrations")
    np.savez_compressed(
        path,
        images=np.stack([item.images for item in demonstrations]),
        gripper_states=np.stack([item.gripper_states for item in demonstrations]),
        commands=np.stack([item.commands for item in demonstrations]),
    )
    return demonstrations
