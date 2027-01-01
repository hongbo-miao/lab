import torch
from network.world_model import WorldModel
from torch.nn import functional
from training.types.memory import Memory
from training.types.training_config import TrainingConfig


def train_world_model(
    world_model: WorldModel,
    optimizer: torch.optim.Optimizer,
    memory: Memory,
    config: TrainingConfig,
) -> None:
    """Learn to guess how each state changed."""
    changes = memory.next_states - memory.states
    world_model.change_scale.copy_(changes.std(dim=0))
    targets = changes / world_model.change_scale
    for _ in range(config.world_model_update_count):
        indices = torch.randint(len(targets), (config.world_model_batch_size,))
        guesses = world_model.predict_scaled_changes(
            memory.states[indices],
            memory.actions[indices],
        )
        loss = functional.mse_loss(guesses, targets[indices])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
