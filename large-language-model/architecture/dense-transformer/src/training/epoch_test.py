import pytest
import torch
from model.transformer import create_model
from training.batch import Batch
from training.epoch import run_epoch


class TestRunEpoch:
    def test_run_epoch_returns_mean_loss_per_token(self) -> None:
        model = create_model(
            source_vocabulary_size=11,
            target_vocabulary_size=11,
            embed_dim=16,
            num_layers=1,
            num_heads=2,
        ).eval()
        criterion = torch.nn.CrossEntropyLoss()
        optimizer = torch.optim.SGD(model.parameters(), lr=0.0)
        scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda _: 1.0)
        short = torch.tensor([[1, 2, 3]])
        long = torch.tensor([[1, 4, 5, 6, 7]])

        def get_mean_loss(*sequences: torch.Tensor) -> float:
            batches = [Batch(sequence, sequence, pad=0) for sequence in sequences]
            loss, _ = run_epoch(
                iter(batches),
                model,
                criterion,
                optimizer,
                scheduler,
                mode="eval",
            )
            return loss

        batch = Batch(short, short, pad=0)
        output = model(batch.src, batch.tgt, batch.source_mask, batch.target_mask)
        short_loss = criterion(model.generator(output)[0], batch.target_y[0]).item()

        assert get_mean_loss(short) == pytest.approx(short_loss)
        assert get_mean_loss(short, long) == pytest.approx(
            (2 * get_mean_loss(short) + 4 * get_mean_loss(long)) / 6,
        )
