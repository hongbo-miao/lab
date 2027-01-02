import logging
import time
from collections.abc import Iterator
from dataclasses import dataclass

from model.transformer import Transformer
from torch import nn
from torch.optim import Optimizer
from torch.optim.lr_scheduler import LambdaLR
from training.batch import Batch

logger = logging.getLogger(__name__)


@dataclass
class TrainState:
    """Training state tracker."""

    step: int = 0
    accum_step: int = 0
    samples: int = 0
    num_tokens: int = 0


def run_epoch(
    data_iter: Iterator[Batch],
    model: Transformer,
    criterion: nn.Module,
    optimizer: Optimizer,
    scheduler: LambdaLR,
    mode: str = "train",
    accum_iter: int = 1,
    train_state: TrainState | None = None,
) -> tuple[float, TrainState]:
    """Run one epoch of training or evaluation."""
    if train_state is None:
        train_state = TrainState()

    start = time.time()
    total_tokens = 0
    total_loss = 0.0
    tokens = 0
    n_accum = 0

    for i, batch in enumerate(data_iter):
        batch_on_device = batch.to(model.device)
        logits = model(
            batch_on_device.src,
            batch_on_device.tgt,
            batch_on_device.source_mask,
            batch_on_device.target_mask,
        )
        y_pred = model.generator(logits)
        loss = criterion(
            y_pred.reshape(-1, y_pred.shape[-1]),
            batch_on_device.target_y.reshape(-1),
        )

        if mode in {"train", "train+log"}:
            loss.backward()
            train_state.step += 1
            train_state.samples += batch_on_device.src.shape[0]
            train_state.num_tokens += batch_on_device.num_tokens.item()

            if i % accum_iter == 0:
                optimizer.step()
                optimizer.zero_grad(set_to_none=True)
                n_accum += 1
                train_state.accum_step += 1
            scheduler.step()

        num_tokens = batch_on_device.num_tokens.item()
        total_loss += loss.item() * num_tokens
        total_tokens += num_tokens
        tokens += num_tokens

        if i % 40 == 1 and (mode in {"train", "train+log"}):
            lr = optimizer.param_groups[0]["lr"]
            elapsed = time.time() - start
            logger.info(
                "Epoch Step: %6d | Accumulation Step: %3d | Loss: %6.2f "
                "| Tokens / Sec: %7.1f | Learning Rate: %6.1e",
                i,
                n_accum,
                loss,
                tokens / elapsed,
                lr,
            )
            start = time.time()
            tokens = 0

    return total_loss / total_tokens, train_state
