import copy
import logging

import torch
from dataset.types.next_movie_example import NextMovieExample
from evaluation.utils.evaluate_retriever import evaluate_retriever
from retrieval.networks.sequence_network import SequenceNetwork
from retrieval.types.training_config import TrainingConfig
from torch.nn import functional

logger = logging.getLogger(__name__)


def train_sequence_network(
    network: SequenceNetwork,
    users: list[torch.Tensor],
    validation_examples: list[NextMovieExample],
    config: TrainingConfig,
    device: torch.device,
) -> None:
    """Teach the network to guess the next movie after each movie of each history."""
    network.to(device)
    optimizer = torch.optim.AdamW(
        network.parameters(),
        lr=config.learning_rate,
        weight_decay=config.weight_decay,
    )
    best_score = 0.0
    best_state = copy.deepcopy(network.state_dict())
    for epoch in range(1, config.epoch_count + 1):
        network.train()
        total_loss = 0.0
        batches = torch.randperm(len(users)).split(config.batch_size)
        for batch in batches:
            sequences = network.pad_histories(
                [
                    crop_history(users[index], network.maximum_length + 1)
                    for index in batch
                ],
            ).to(device)
            scores = network(sequences[:, :-1]) @ network.movie_vectors.T
            loss = functional.cross_entropy(
                scores.flatten(0, 1),
                sequences[:, 1:].flatten(),
                ignore_index=network.padding_index,
            )
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total_loss += loss.item()
        if epoch % config.evaluation_interval == 0:
            metrics = evaluate_retriever(network, validation_examples)
            logger.info(
                f"Epoch {epoch}/{config.epoch_count}: loss {total_loss / len(batches):.3f}, "
                f"validation NDCG@10 {metrics.ndcg_at_10:.4f}",
            )
            if metrics.ndcg_at_10 > best_score:
                best_score = metrics.ndcg_at_10
                best_state = copy.deepcopy(network.state_dict())
    network.load_state_dict(best_state)
    network.cpu()


def crop_history(history: torch.Tensor, maximum_length: int) -> torch.Tensor:
    """Pick a random part of a long history, so each epoch sees different parts."""
    start = int(torch.randint(max(1, len(history) - maximum_length + 1), ()))
    return history[start : start + maximum_length]
