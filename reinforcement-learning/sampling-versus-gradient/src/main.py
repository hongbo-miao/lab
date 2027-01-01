import logging
import statistics
from pathlib import Path

import torch
from environment.types.task import Task
from environment.utils.create_start_states import create_start_states
from evaluation.types.learning_result import LearningResult
from evaluation.types.scene import Scene
from evaluation.utils.measure_world_model_error import measure_world_model_error
from evaluation.utils.play import play
from evaluation.utils.save_learning_curve import save_learning_curve
from evaluation.utils.save_video import save_video
from network.policy_network import PolicyNetwork
from network.world_model import WorldModel
from training.types.training_config import TrainingConfig
from training.utils.learn_by_sampling import learn_by_sampling
from training.utils.learn_by_simulator_gradient import learn_by_simulator_gradient
from training.utils.learn_by_world_model_gradient import learn_by_world_model_gradient
from training.utils.train import train

logger = logging.getLogger(__name__)

OUTPUT_DIRECTORY = Path("output")
VIDEO_SCENES = (
    (Task.BALANCE, 1000),
    (Task.BALANCE, 30000),
    (Task.SWING_UP, 5000),
    (Task.SWING_UP, 300000),
)
VIDEO_STEP_COUNT = 120


def learn_three_ways(
    task: Task,
    seed: int,
    config: TrainingConfig,
) -> tuple[list[LearningResult], WorldModel]:
    world_model = WorldModel()
    results = []
    for method, learn in {
        "Sampling (PPO)": learn_by_sampling,
        "Gradient (differentiable simulator)": learn_by_simulator_gradient,
        "Gradient (world model)": lambda policy, task, config: (
            learn_by_world_model_gradient(
                policy,
                world_model,
                task,
                config,
            )
        ),
    }.items():
        torch.manual_seed(seed)
        policy = PolicyNetwork()
        result = train(
            method,
            policy,
            learn(policy, task, config),
            task,
            config.max_training_seconds,
        )
        solved = (
            f"solved after {result.solved_step_count:,} steps"
            if result.solved_step_count is not None
            else f"not solved after {result.environment_step_counts[-1]:,} steps"
        )
        logger.info(
            f"{task}, seed {seed}, {method}: {solved}, {result.seconds:.1f} seconds",
        )
        results.append(result)
    return results, world_model


def log_summary(task: Task, runs: list[list[LearningResult]]) -> None:
    for results in zip(*runs, strict=True):
        solved = [
            r.solved_step_count for r in results if r.solved_step_count is not None
        ]
        steps = (
            f"{statistics.median_low(solved):,} steps ({min(solved):,} to {max(solved):,})"
            if solved
            else "-"
        )
        seconds = statistics.median(result.seconds for result in results)
        logger.info(
            f"{task}, {results[0].method}: solved {len(solved)} of {len(results)}, "
            f"{steps}, {seconds:.1f} seconds",
        )


def main(config: TrainingConfig) -> None:
    torch.set_num_threads(1)
    runs_by_task = {}
    for task in Task:
        runs = [learn_three_ways(task, seed, config) for seed in config.seeds]
        runs_by_task[task] = [results for results, _ in runs]
        log_summary(task, runs_by_task[task])
        if task == Task.BALANCE:
            results, world_model = runs[0]
            policy = results[-1].policies[-1]
            for start in Task:
                error = measure_world_model_error(
                    world_model,
                    policy,
                    start,
                    config.look_ahead,
                )
                logger.info(
                    f"World model trained on {task}, starting from {start}: "
                    f"{error:.1f} degrees off after {config.look_ahead} steps",
                )

    torch.manual_seed(0)
    first_results = {task: runs[0] for task, runs in runs_by_task.items()}
    start_states = {task: create_start_states(task, 1) for task in Task}
    scenes = [
        Scene(
            f"{task.capitalize()}, after at most {environment_step_count:,} simulator steps",
            {
                result.method: play(
                    result.get_policy_at(environment_step_count),
                    start_states[task],
                    VIDEO_STEP_COUNT,
                )[:, 0]
                for result in first_results[task]
            },
        )
        for task, environment_step_count in VIDEO_SCENES
    ]
    save_video(scenes, OUTPUT_DIRECTORY / "three-ways.gif")
    save_learning_curve(
        first_results[Task.BALANCE],
        OUTPUT_DIRECTORY / "learning-curve.png",
    )
    logger.info(f"Saved the video and the learning curve in {OUTPUT_DIRECTORY}")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    main(TrainingConfig())
