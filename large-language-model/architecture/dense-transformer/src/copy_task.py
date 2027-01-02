import logging
import math
from collections.abc import Iterator

import torch
from model.attention import create_causal_mask
from model.transformer import create_model
from torch import nn
from training.batch import Batch
from training.epoch import run_epoch
from training.schedule import cosine_schedule_with_warmup

from inference import greedy_decode

logger = logging.getLogger(__name__)

PADDING_TOKEN_ID = 0
START_TOKEN_ID = 1


def data_generator(
    vocabulary_size: int,
    batch_size: int,
    nbatches: int,
) -> Iterator[Batch]:
    """Generate synthetic data for copy task."""
    for _i in range(nbatches):
        data = torch.randint(1, vocabulary_size, size=(batch_size, 10))
        data[:, 0] = START_TOKEN_ID
        src = data.requires_grad_(requires_grad=False).clone().detach()
        tgt = data.requires_grad_(requires_grad=False).clone().detach()
        yield Batch(src, tgt, pad=PADDING_TOKEN_ID)


def inference_test() -> None:
    """Test inference with an untrained model."""
    test_model = create_model(
        source_vocabulary_size=11,
        target_vocabulary_size=11,
        embed_dim=512,
        num_layers=2,
        num_heads=8,
        dropout=0.1,
        pre_norm=True,
        pe_type="fixed",
    )
    test_model.generator.final_proj.weight = nn.Parameter(
        torch.randn_like(test_model.generator.final_proj.weight),
    )
    test_model.eval()

    src = torch.LongTensor([[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]])
    source_mask = torch.ones(1, 1, 10)
    memory = test_model.encode(src, source_mask)
    ys = torch.full((1, 1), START_TOKEN_ID).type_as(src)

    for _i in range(9):
        target_mask = create_causal_mask(ys.size(1)).type_as(src.data)
        out = test_model.decode(ys, memory, source_mask, target_mask)
        prob = test_model.generator(out[:, -1])
        _, next_word = torch.max(prob, dim=1)
        next_word = next_word.data[0]
        ys = torch.cat(
            [ys, torch.empty(1, 1).type_as(src.data).fill_(next_word)],
            dim=1,
        )
    logger.info("Example Untrained Model Prediction: %s", ys)


def run_inference_tests() -> None:
    """Run inference tests with untrained model."""
    logger.info("Running inference tests with untrained model...")
    for _ in range(10):
        inference_test()
    logger.info("-" * 50)


def run_toy_example(
    num_epochs: int = 10,
    pre_norm: bool = True,
    device: str = "cpu",
) -> None:
    """Run toy copy task training example."""
    vocabulary_size = 11
    criterion = nn.CrossEntropyLoss(label_smoothing=0.1)
    model = create_model(
        vocabulary_size,
        vocabulary_size,
        embed_dim=512,
        num_layers=2,
        pre_norm=pre_norm,
        device=device,
    )

    num_batches = 20
    batch_size = 80
    warmup_ratio = 0.1
    num_training_steps = num_epochs * num_batches
    num_warmup_steps = math.ceil(num_training_steps * warmup_ratio)
    base_lr = 0.001

    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=base_lr,
        betas=(0.9, 0.98),
        eps=1e-9,
    )
    lr_scheduler = cosine_schedule_with_warmup(
        optimizer,
        num_warmup_steps,
        num_training_steps,
    )

    for epoch in range(num_epochs):
        logger.info("\n--- Epoch %d/%d ---", epoch + 1, num_epochs)
        model.train()
        epoch_loss, _ = run_epoch(
            data_generator(vocabulary_size, batch_size, nbatches=num_batches),
            model,
            criterion,
            optimizer,
            lr_scheduler,
            mode="train",
        )
        logger.info("Epoch Loss: %.2f", epoch_loss)

    model.eval()
    logger.info("\n--- Inference after training ---")

    # Inference examples
    test_cases = [
        torch.LongTensor([[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]]),
        torch.LongTensor([[1, 3, 5, 7, 9]]),
        torch.LongTensor([[1, 9, 2, 6, 4, 1, 6, 9, 8, 9]]),
    ]

    for i, test_case in enumerate(test_cases, 1):
        source_tensor = test_case.to(model.device)
        max_len = source_tensor.shape[1]
        source_mask = torch.ones(1, 1, max_len).to(model.device)
        pred = greedy_decode(
            model,
            source_tensor,
            source_mask,
            max_len=max_len,
            start_symbol=START_TOKEN_ID,
        )
        logger.info("\nExample %d:", i)
        logger.info("Target:    %s", test_case)
        logger.info("Predicted: %s", pred)
