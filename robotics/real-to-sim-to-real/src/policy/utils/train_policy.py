import logging
import os

import numpy as np
import torch
from policy.networks.push_policy import PushPolicy
from policy.types.training_config import TrainingConfig
from task.push_task import PUSH_STEP_COUNT, PushTask
from task.types.conditions import Conditions
from torch import nn
from world.mujoco_world import MujocoWorld

logger = logging.getLogger(__name__)

ITERATIONS_PER_LOG = 10


def calculate_rewards(distances_m: np.ndarray) -> np.ndarray:
    """Closer is better, and the last few centimeters count extra."""
    return np.exp(-distances_m / 0.1) - distances_m


def train_policy(
    conditions: list[Conditions],
    config: TrainingConfig,
) -> PushPolicy:
    """Practice with PPO, on one simulated table for each of the conditions."""
    torch.manual_seed(config.seed)
    policy = PushPolicy()
    optimizer = torch.optim.Adam(policy.parameters(), lr=config.learning_rate)
    with MujocoWorld(
        [item.physics for item in conditions],
        os.cpu_count() or 1,
    ) as world:
        task = PushTask(
            world,
            [item.camera for item in conditions],
            np.random.default_rng(config.seed),
        )
        for iteration in range(1, config.iteration_count + 1):
            for group in optimizer.param_groups:
                group["lr"] = config.learning_rate * (
                    1 - (iteration - 1) / config.iteration_count
                )
            distances_m = practice(task, policy, optimizer, config)
            if iteration % ITERATIONS_PER_LOG == 0:
                logger.info(
                    f"Iteration {iteration}/{config.iteration_count}: "
                    f"stops {np.median(distances_m) * 100:.1f} cm from the target",
                )
    return policy


def practice(
    task: PushTask,
    policy: PushPolicy,
    optimizer: torch.optim.Optimizer,
    config: TrainingConfig,
) -> np.ndarray:
    """Push once on every table, then improve the policy. Return how far the pucks stopped."""
    observations, actions = [], []
    observation = torch.from_numpy(task.reset())
    with torch.no_grad():
        for _ in range(PUSH_STEP_COUNT):
            action = policy.get_distribution(observation).sample()
            observations.append(observation)
            actions.append(action)
            observation = torch.from_numpy(task.step(action.numpy()))
        distances_m = task.wait()

        # (step, table, ...)
        observations_t, actions_t = torch.stack(observations), torch.stack(actions)
        log_probabilities = (
            policy.get_distribution(observations_t).log_prob(actions_t).sum(dim=-1)
        )
        values = policy.critic(observations_t)[..., 0]
        # The only reward comes at the end, so each step is judged by how the critic's guess changes
        next_values = torch.cat(
            [
                values[1:],
                torch.from_numpy(calculate_rewards(distances_m)).float()[None],
            ],
        )
        advantages = torch.zeros_like(values)
        advantage = torch.zeros(values.shape[1])
        for step in reversed(range(PUSH_STEP_COUNT)):
            advantage = (
                next_values[step] - values[step] + config.discount_trace * advantage
            )
            advantages[step] = advantage
        returns = advantages + values

    observations_t = observations_t.flatten(0, 1)
    actions_t = actions_t.flatten(0, 1)
    log_probabilities, advantages, returns = (
        item.flatten() for item in (log_probabilities, advantages, returns)
    )
    advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)
    for _ in range(config.epoch_count):
        for indexes in torch.randperm(len(returns)).split(config.batch_size):
            distribution = policy.get_distribution(observations_t[indexes])
            ratios = (
                distribution.log_prob(actions_t[indexes]).sum(dim=-1)
                - log_probabilities[indexes]
            ).exp()
            clipped_ratios = ratios.clamp(1 - config.clip_range, 1 + config.clip_range)
            actor_loss = -torch.min(
                ratios * advantages[indexes],
                clipped_ratios * advantages[indexes],
            ).mean()
            critic_loss = nn.functional.mse_loss(
                policy.critic(observations_t[indexes])[..., 0],
                returns[indexes],
            )
            optimizer.zero_grad()
            (actor_loss + critic_loss).backward()
            nn.utils.clip_grad_norm_(policy.parameters(), 0.5)
            optimizer.step()
    return distances_m
