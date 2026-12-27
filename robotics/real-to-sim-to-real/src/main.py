import logging
from functools import partial
from pathlib import Path

import torch
from evaluation.utils.evaluate_policy import evaluate_policy
from evaluation.utils.record_pushes import record_pushes
from isaaclab.app import launch_simulation
from measurement.utils.measure_videos import measure_videos
from measurement.utils.record_slides import record_slides
from practice.train_policy import train_policy
from task.push_task import PushTask
from world.constants.scene import PUCK_RADIUS_M, TARGET_RADIUS_M
from world.isaac_world import IsaacWorld, create_simulation_config
from world.mujoco_world import MujocoWorld
from world.utils.create_conditions import randomize_conditions, repeat_conditions

logger = logging.getLogger(__name__)

OUTPUT_DIRECTORY = Path("output")
SEED = 42
PUCK_HUE_DEG = 220
# The "real" table. The training never reads these values
create_real_conditions = partial(
    repeat_conditions,
    friction=0.17,
    puck_mass_kg=0.2,
    motor_gain=8,
    camera_noise_m=0.003,
    camera_delay_steps=1,
)

GUESSED_FRICTION = 0.35
UNKNOWN_FRICTION_RANGE = (0.1, 0.5)
MEASUREMENT_ERROR = 0.05
SLIDE_COUNT = 5
TRAINING_TABLE_COUNT = 4096
TEST_COUNT = 100
FILMED_PUSH_COUNT = 4


def run(practice_world: IsaacWorld) -> None:
    # Real to sim
    real_world = MujocoWorld(SLIDE_COUNT)
    real_world.apply_conditions(create_real_conditions(SLIDE_COUNT))
    friction = measure_videos(
        record_slides(real_world, OUTPUT_DIRECTORY),
        PUCK_HUE_DEG,
        2 * PUCK_RADIUS_M,
        practice_world,
    )
    logger.info(f"Measured friction {friction:.3f}")

    # Train in sim
    count = TRAINING_TABLE_COUNT
    practices = {
        "guessed": repeat_conditions(count, GUESSED_FRICTION),
        "randomized": randomize_conditions(count, UNKNOWN_FRICTION_RANGE),
        "measured": repeat_conditions(count, friction),
        "measured_and_randomized": randomize_conditions(
            count,
            (friction * (1 - MEASUREMENT_ERROR), friction * (1 + MEASUREMENT_ERROR)),
        ),
    }
    for name, conditions in practices.items():
        logger.info(f"Training with {name} friction")
        policy_path = OUTPUT_DIRECTORY / f"{name}.pt"
        train_policy(PushTask(practice_world, conditions), policy_path)

        # Sim to real, with the same targets for every policy
        torch.manual_seed(SEED)
        distances_m = evaluate_policy(
            policy_path,
            PushTask(MujocoWorld(TEST_COUNT), create_real_conditions(TEST_COUNT)),
        )
        logger.info(
            f"{name}: {(distances_m < TARGET_RADIUS_M).sum()} of {TEST_COUNT} pucks stop within "
            f"{TARGET_RADIUS_M * 100:.0f} cm of the target in the real world, "
            f"median {distances_m.median() * 100:.1f} cm",
        )
        record_pushes(
            policy_path,
            PushTask(
                MujocoWorld(FILMED_PUSH_COUNT),
                create_real_conditions(FILMED_PUSH_COUNT),
            ),
            OUTPUT_DIRECTORY / f"{name}.mp4",
        )


def main() -> None:
    OUTPUT_DIRECTORY.mkdir(exist_ok=True)
    torch.manual_seed(SEED)
    config = create_simulation_config("cuda:0")
    with launch_simulation(config, {"headless": True, "info": True}):
        run(IsaacWorld(TRAINING_TABLE_COUNT, config))


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    main()
