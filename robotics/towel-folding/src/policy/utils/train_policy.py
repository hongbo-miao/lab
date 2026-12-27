import logging

import numpy as np
import torch
from demonstration.types.demonstration import Demonstration
from policy.networks.policy_network import CHUNK_LENGTH, PolicyNetwork
from policy.types.policy_kind import PolicyKind
from policy.types.training_config import TrainingConfig
from policy.utils.create_command_chunks import create_command_chunks

logger = logging.getLogger(__name__)

STEPS_PER_LOG = 500


def train_policy(
    kind: PolicyKind,
    demonstrations: list[Demonstration],
    config: TrainingConfig,
    device: torch.device,
) -> PolicyNetwork:
    """Teach the network to give the same commands as the demonstrations."""
    torch.manual_seed(config.seed)
    images = torch.from_numpy(
        np.concatenate([item.images for item in demonstrations]),
    ).permute(0, 3, 1, 2)
    gripper_states = torch.from_numpy(
        np.concatenate([item.gripper_states for item in demonstrations]),
    )
    command_chunks = torch.from_numpy(
        np.concatenate(
            [
                create_command_chunks(item.commands, CHUNK_LENGTH)
                for item in demonstrations
            ],
        ),
    )

    network = PolicyNetwork(kind)
    network.command_mean.copy_(command_chunks.mean(dim=(0, 1)))
    network.command_scale.copy_(command_chunks.std(dim=(0, 1)))
    network.to(device)
    optimizer = torch.optim.AdamW(
        network.parameters(),
        lr=config.learning_rate,
        weight_decay=config.weight_decay,
    )
    scheduler = torch.optim.lr_scheduler.OneCycleLR(
        optimizer,
        max_lr=config.learning_rate,
        total_steps=config.step_count,
        pct_start=0.05,
    )

    total_loss = torch.zeros((), device=device)
    for step in range(1, config.step_count + 1):
        indexes = torch.randint(len(images), (config.batch_size,))
        loss = network.calculate_loss(
            images[indexes].to(device).float() / 255,
            gripper_states[indexes].to(device),
            command_chunks[indexes].to(device),
        )
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        scheduler.step()
        total_loss += loss.detach()
        if step % STEPS_PER_LOG == 0:
            logger.info(
                f"{kind}, step {step}/{config.step_count}: "
                f"loss {total_loss.item() / STEPS_PER_LOG:.4f}",
            )
            total_loss.zero_()
    return network.cpu().eval()
