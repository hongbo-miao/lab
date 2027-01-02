import copy_task
import pytest
import torch
from model.transformer import Transformer


class TestRunToyExample:
    def test_toy_example_starts_like_training_data(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        starts = []

        def record_starts(
            _model: Transformer,
            source: torch.Tensor,
            _source_mask: torch.Tensor,
            max_len: int,  # noqa: ARG001
            start_symbol: int,
        ) -> torch.Tensor:
            starts.extend([source[0, 0].item(), start_symbol])
            return source

        monkeypatch.setattr(copy_task, "greedy_decode", record_starts)
        copy_task.run_toy_example(num_epochs=0)
        batch = next(copy_task.data_generator(11, batch_size=4, nbatches=1))

        assert set(starts) == set(batch.src[:, 0].tolist())
