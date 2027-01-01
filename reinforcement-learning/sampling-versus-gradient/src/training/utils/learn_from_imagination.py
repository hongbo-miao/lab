from collections.abc import Iterator

import torch
from environment.types.task import Task
from network.policy_network import PolicyNetwork
from network.world_model import WorldModel
from training.types.memory import Memory
from training.types.training_config import TrainingConfig
from training.utils.improve_policy_by_gradient import improve_policy_by_gradient
from training.utils.practice import practice
from training.utils.train_world_model import train_world_model

FIRST_NOISE_SCALE = 0.6
NOISE_SCALE = 0.18


def learn_from_imagination(
    policy: PolicyNetwork,
    world_model: WorldModel,
    task: Task,
    config: TrainingConfig,
) -> Iterator[int]:
    """Practice a little, learn the physics, then follow the gradient through the guess."""
    policy_optimizer = torch.optim.Adam(
        policy.parameters(),
        lr=config.policy_learning_rate,
    )
    world_model_optimizer = torch.optim.Adam(
        world_model.parameters(),
        lr=config.world_model_learning_rate,
    )
    memory = practice(policy, task, config, FIRST_NOISE_SCALE)
    while True:
        train_world_model(world_model, world_model_optimizer, memory, config)
        for _ in range(config.imagination_update_count):
            indices = torch.randint(
                len(memory.states),
                (config.imagination_batch_size,),
            )
            improve_policy_by_gradient(
                policy,
                policy_optimizer,
                world_model,
                task,
                memory.states[indices],
                config,
            )
        yield len(memory.states)
        new_memory = practice(policy, task, config, NOISE_SCALE)
        memory = Memory(
            states=torch.cat([memory.states, new_memory.states]),
            actions=torch.cat([memory.actions, new_memory.actions]),
            next_states=torch.cat([memory.next_states, new_memory.next_states]),
        )
