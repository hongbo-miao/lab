import logging
from collections.abc import Callable

import torch
from evaluation.constants import PRACTICE
from evaluation.types.episodes import MAX_ANGLE_ERROR_RAD, MAX_POSITION_ERROR_M
from torch import nn
from torch.nn import functional
from training.networks.policy_network import PolicyNetwork, create_network
from training.types.training_config import TrainingConfig
from training.utils.create_features import create_features
from training.utils.create_joint_speeds import create_joint_speeds
from training.utils.measure_progress import measure_progress
from world.push_world import EPISODE_STEP_COUNT, PushWorld
from world.utils.measure_errors import measure_angle_errors, measure_position_errors

logger = logging.getLogger(__name__)

IN_PLACE_REWARD = 0.3
PROGRESS_REWARD = 30
TRAINING_SEED = 1_000_000


def train_policy(
    config: TrainingConfig,
    seed: int,
    check: Callable[[PolicyNetwork, int], None],
) -> PolicyNetwork:
    """Learn with PPO: try random speeds, and do more of what went better than expected."""
    torch.manual_seed(seed)
    policy = PolicyNetwork(config.start_noise)
    critic = create_network(1)
    parameters = [*policy.parameters(), *critic.parameters()]
    optimizer = torch.optim.Adam(parameters, lr=config.learning_rate)
    steps_per_update = config.world_count * config.rollout_length
    update_count = max(1, config.step_count // steps_per_update)

    with PushWorld(PRACTICE, config.world_count, TRAINING_SEED + seed) as world:
        # Start at different times, so that the episodes don't all end together
        ages = world.random.integers(0, EPISODE_STEP_COUNT, config.world_count)
        observations = world.observe()
        features = create_features(observations)
        for update in range(1, update_count + 1):
            optimizer.param_groups[0]["lr"] = config.learning_rate * (
                1 - 0.9 * (update - 1) / update_count
            )
            steps = []
            for _ in range(config.rollout_length):
                with torch.no_grad():
                    distribution = policy(features)
                    actions = distribution.sample()
                    values = critic(features).squeeze(-1)
                progress = measure_progress(world)
                world.step(create_joint_speeds(observations, actions.numpy()))
                rewards = PROGRESS_REWARD * (
                    measure_progress(world) - progress
                ) + IN_PLACE_REWARD * (
                    (
                        measure_position_errors(world.boxes, world.targets)
                        < MAX_POSITION_ERROR_M
                    )
                    & (
                        measure_angle_errors(world.boxes, world.targets)
                        < MAX_ANGLE_ERROR_RAD
                    )
                )
                with torch.no_grad():
                    next_values = critic(create_features(world.observe())).squeeze(-1)
                ages += 1
                is_over = ages >= EPISODE_STEP_COUNT
                steps.append(
                    (
                        features,
                        actions,
                        distribution.log_prob(actions).sum(-1),
                        torch.as_tensor(rewards, dtype=torch.float32),
                        values,
                        next_values,
                        torch.as_tensor(~is_over),
                    ),
                )
                world.reset(is_over)
                ages[is_over] = 0
                observations = world.observe()
                features = create_features(observations)

            advantages = []
            advantage = torch.zeros(config.world_count)
            for *_, rewards, values, next_values, is_continuing in reversed(steps):
                surprise = rewards + config.discount_factor * next_values - values
                advantage = (
                    surprise
                    + config.discount_factor
                    * config.gae_lambda
                    * is_continuing
                    * advantage
                )
                advantages.append(advantage)
            all_advantages = torch.cat(advantages[::-1])
            all_features, all_actions, old_log_probabilities, _, values, *_ = (
                torch.cat(tensors) for tensors in zip(*steps, strict=True)
            )
            returns = all_advantages + values
            all_advantages = (
                all_advantages - all_advantages.mean()
            ) / all_advantages.std()

            for _ in range(config.epoch_count):
                for indices in torch.randperm(len(returns)).split(config.batch_size):
                    distribution = policy(all_features[indices])
                    ratios = torch.exp(
                        distribution.log_prob(all_actions[indices]).sum(-1)
                        - old_log_probabilities[indices],
                    )
                    clipped_ratios = ratios.clamp(
                        1 - config.clip_range,
                        1 + config.clip_range,
                    )
                    policy_loss = -torch.min(
                        ratios * all_advantages[indices],
                        clipped_ratios * all_advantages[indices],
                    ).mean()
                    critic_loss = functional.mse_loss(
                        critic(all_features[indices]).squeeze(-1),
                        returns[indices],
                    )
                    entropy = distribution.entropy().sum(-1).mean()
                    optimizer.zero_grad()
                    (
                        policy_loss
                        + 0.5 * critic_loss
                        - config.entropy_weight * entropy
                    ).backward()
                    nn.utils.clip_grad_norm_(parameters, config.max_gradient_norm)
                    optimizer.step()
            if update % config.check_interval == 0 or update == update_count:
                check(policy, update * steps_per_update)
    return policy
