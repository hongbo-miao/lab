from collections.abc import Iterator

import torch
from environment.types.task import Task
from environment.utils.calculate_rewards import calculate_rewards
from environment.utils.create_start_states import create_start_states
from environment.utils.is_failed import is_failed
from environment.utils.move_cart_pole import move_cart_pole
from environment.utils.observe import observe
from network.policy_network import PolicyNetwork
from network.utils.create_network import create_network
from torch import nn
from torch.distributions import Normal
from torch.nn import functional
from training.types.training_config import TrainingConfig


def learn_by_sampling(
    policy: PolicyNetwork,
    task: Task,
    config: TrainingConfig,
) -> Iterator[int]:
    """Learn with PPO: do more of what scored better than the critic expected."""
    critic = create_network(5, 1, hidden_size=64)
    log_noise = nn.Parameter(torch.tensor([config.start_noise]).log())
    parameters = [*policy.parameters(), *critic.parameters(), log_noise]
    optimizer = torch.optim.Adam(parameters, lr=config.sampling_learning_rate)
    environment_step_count = 0
    while True:
        # Sample
        steps = []
        states = create_start_states(task, config.sampling_episode_count)
        with torch.no_grad():
            for _ in range(config.episode_length):
                observations = observe(states)
                # The noise is added before tanh, which keeps every push within -1 and 1
                distribution = Normal(policy.layers(observations), log_noise.exp())
                choices = distribution.sample()
                actions = torch.tanh(choices)
                next_states = move_cart_pole(states, actions)
                failures = is_failed(task, next_states)
                steps.append(
                    (
                        observations,
                        choices,
                        distribution.log_prob(choices).squeeze(-1),
                        calculate_rewards(task, next_states, actions),
                        critic(observations).squeeze(-1),
                        critic(observe(next_states)).squeeze(-1) * ~failures,
                        ~failures,
                    ),
                )
                states = torch.where(
                    failures[:, None],
                    create_start_states(task, config.sampling_episode_count),
                    next_states,
                )
        environment_step_count += config.sampling_episode_count * config.episode_length

        # Judge
        advantages = []
        advantage = torch.zeros(config.sampling_episode_count)
        for *_, rewards, values, next_values, is_continuing in reversed(steps):
            surprise = rewards + config.discount_factor * next_values - values
            advantage = (
                surprise
                + config.discount_factor * config.gae_lambda * is_continuing * advantage
            )
            advantages.append(advantage)
        all_advantages = torch.cat(advantages[::-1])
        observations, choices, old_log_probabilities, _, values, _, _ = (
            torch.cat(tensors) for tensors in zip(*steps, strict=True)
        )
        returns = all_advantages + values
        all_advantages = (all_advantages - all_advantages.mean()) / all_advantages.std()

        # Learn
        for _ in range(config.sampling_epoch_count):
            for indices in torch.randperm(len(choices)).split(
                config.sampling_batch_size,
            ):
                distribution = Normal(
                    policy.layers(observations[indices]),
                    log_noise.exp(),
                )
                ratios = torch.exp(
                    distribution.log_prob(choices[indices]).squeeze(-1)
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
                    critic(observations[indices]).squeeze(-1),
                    returns[indices],
                )
                optimizer.zero_grad()
                (policy_loss + 0.5 * critic_loss).backward()
                nn.utils.clip_grad_norm_(parameters, config.max_gradient_norm)
                optimizer.step()
        yield environment_step_count
