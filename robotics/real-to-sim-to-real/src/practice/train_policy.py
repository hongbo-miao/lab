import logging
from pathlib import Path

import torch
from practice.push_env import PushEnv
from rsl_rl.runners import OnPolicyRunner
from task.push_task import PUSH_STEP_COUNT, PushTask

logger = logging.getLogger(__name__)

ITERATION_COUNT = 100
ITERATIONS_PER_LOG = 10

TRAINING_CONFIG = {
    # One update after every push
    "num_steps_per_env": PUSH_STEP_COUNT,
    "save_interval": ITERATION_COUNT,
    "obs_groups": {"actor": ["policy"], "critic": ["policy"]},
    "actor": {
        "class_name": "MLPModel",
        "hidden_dims": [64, 64],
        "activation": "tanh",
        "distribution_cfg": {"class_name": "GaussianDistribution", "init_std": 0.5},
    },
    # Guesses how well the push will end. Only used in training
    "critic": {
        "class_name": "MLPModel",
        "hidden_dims": [64, 64],
        "activation": "tanh",
    },
    "algorithm": {
        "class_name": "PPO",
        "num_learning_epochs": 8,
        "num_mini_batches": 8,
        "learning_rate": 1e-3,
        "schedule": "adaptive",
        "desired_kl": 0.01,
        # The only reward comes at the end, so it must not count less than an early one
        "gamma": 1.0,
        "lam": 0.95,
        "entropy_coef": 0.0,
        "value_loss_coef": 1.0,
        "use_clipped_value_loss": True,
        "clip_param": 0.2,
        "max_grad_norm": 0.5,
    },
}


def train_policy(
    task: PushTask,
    path: Path,
    iteration_count: int = ITERATION_COUNT,
) -> None:
    """Practice with PPO, and save the policy."""
    env = PushEnv(task)
    runner = OnPolicyRunner(env, TRAINING_CONFIG, log_dir=None, device=env.device)
    for iteration in range(ITERATIONS_PER_LOG, iteration_count + 1, ITERATIONS_PER_LOG):
        runner.learn(ITERATIONS_PER_LOG)
        logger.info(
            f"Iteration {iteration}/{iteration_count}: "
            f"stops {torch.median(env.distances_m) * 100:.1f} cm from the target",
        )
    runner.export_policy_to_jit(str(path.parent), path.name)
