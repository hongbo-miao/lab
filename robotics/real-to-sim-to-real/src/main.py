import logging
from pathlib import Path

import numpy as np
import torch
from evaluation.utils.evaluate_policy import evaluate_policy
from evaluation.utils.record_pushes import record_pushes
from measurement.utils.measure_videos import measure_videos
from measurement.utils.record_slides import record_slides
from policy.types.training_config import TrainingConfig
from policy.utils.train_policy import train_policy
from task.push_task import PushTask
from task.types.camera import Camera
from task.types.conditions import Conditions
from task.utils.randomize_conditions import randomize_conditions
from world.constants.scene import PUCK_RADIUS_M, TARGET_RADIUS_M
from world.drake_world import DrakeWorld
from world.types.physics import Physics

logger = logging.getLogger(__name__)

OUTPUT_DIRECTORY = Path("output")
PUCK_HUE_DEG = 220
# The "real" world. Training never reads these values
REAL_PHYSICS = Physics(friction=0.17, puck_mass_kg=0.2, motor_gain=8)
REAL_CAMERA = Camera(noise_m=0.003, delay_steps=1)

GUESSED_FRICTION = 0.35
UNKNOWN_FRICTION_RANGE = (0.1, 0.5)
MEASUREMENT_ERROR = 0.05
SLIDE_COUNT = 5
TRAINING_TABLE_COUNT = 1024
TEST_COUNT = 100
FILMED_PUSH_COUNT = 4


def create_real_task(count: int, seed: int) -> PushTask:
    return PushTask(
        DrakeWorld(REAL_PHYSICS, count),
        [REAL_CAMERA] * count,
        np.random.default_rng(seed),
    )


def main() -> None:
    OUTPUT_DIRECTORY.mkdir(exist_ok=True)
    config = TrainingConfig()

    # Real to sim
    videos = record_slides(
        DrakeWorld(REAL_PHYSICS, SLIDE_COUNT),
        OUTPUT_DIRECTORY,
        config.seed,
    )
    friction = measure_videos(videos, PUCK_HUE_DEG, 2 * PUCK_RADIUS_M)
    logger.info(
        f"Measured friction {friction:.3f}, the hidden one is {REAL_PHYSICS.friction}",
    )

    # Train in sim
    def repeat(friction: float) -> list[Conditions]:
        return [Conditions(Physics(friction), Camera())] * TRAINING_TABLE_COUNT

    def randomize(friction_range: tuple[float, float]) -> list[Conditions]:
        return randomize_conditions(
            friction_range,
            TRAINING_TABLE_COUNT,
            np.random.default_rng(config.seed),
        )

    practices = {
        "guessed": repeat(GUESSED_FRICTION),
        "randomized": randomize(UNKNOWN_FRICTION_RANGE),
        "measured": repeat(friction),
        "measured_and_randomized": randomize(
            (friction * (1 - MEASUREMENT_ERROR), friction * (1 + MEASUREMENT_ERROR)),
        ),
    }
    for name, conditions in practices.items():
        logger.info(f"Training with {name} friction")
        policy = train_policy(conditions, config)
        torch.save(policy.state_dict(), OUTPUT_DIRECTORY / f"{name}.pt")

        # Sim to real
        distances_m = evaluate_policy(policy, create_real_task(TEST_COUNT, seed=1))
        logger.info(
            f"{name}: {np.sum(distances_m < TARGET_RADIUS_M)} of {TEST_COUNT} pucks "
            f"stop within {TARGET_RADIUS_M * 100:.0f} cm of the target in the real world, "
            f"median {np.median(distances_m) * 100:.1f} cm",
        )
        record_pushes(
            policy,
            create_real_task(FILMED_PUSH_COUNT, seed=2),
            OUTPUT_DIRECTORY / f"{name}.mp4",
        )


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    main()
