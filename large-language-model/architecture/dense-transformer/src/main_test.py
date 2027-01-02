import main
import pytest
import torch


class TestTransformer:
    def test_greedy_decode_generates_tokens(self) -> None:
        model = main.create_model(
            source_vocabulary_size=11,
            target_vocabulary_size=11,
            embed_dim=16,
            num_layers=1,
            num_heads=2,
        )
        source = torch.tensor([[1, 2, 3, 4]])

        tokens = main.greedy_decode(
            model,
            source,
            torch.ones(1, 1, 4),
            max_len=5,
            start_symbol=1,
        )

        assert tokens.shape == (1, 5)
        assert tokens[0, 0] == 1

    def test_causal_mask_hides_future_tokens(self) -> None:
        assert main.create_causal_mask(2).tolist() == [[[True, False], [True, True]]]

    def test_run_epoch_returns_mean_loss_per_token(self) -> None:
        model = main.create_model(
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
            batches = [
                main.Batch(sequence, sequence, pad=main.PADDING_TOKEN_ID)
                for sequence in sequences
            ]
            loss, _ = main.run_epoch(
                iter(batches),
                model,
                criterion,
                optimizer,
                scheduler,
                mode="eval",
            )
            return loss

        batch = main.Batch(short, short, pad=main.PADDING_TOKEN_ID)
        output = model(batch.src, batch.tgt, batch.source_mask, batch.target_mask)
        short_loss = criterion(model.generator(output)[0], batch.target_y[0]).item()

        assert get_mean_loss(short) == pytest.approx(short_loss)
        assert get_mean_loss(short, long) == pytest.approx(
            (2 * get_mean_loss(short) + 4 * get_mean_loss(long)) / 6,
        )

    def test_toy_example_starts_like_training_data(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        starts = []

        def record_starts(
            _model: main.Transformer,
            source: torch.Tensor,
            _source_mask: torch.Tensor,
            max_len: int,  # noqa: ARG001
            start_symbol: int,
        ) -> torch.Tensor:
            starts.extend([source[0, 0].item(), start_symbol])
            return source

        monkeypatch.setattr(main, "greedy_decode", record_starts)
        main.run_toy_example(num_epochs=0)
        batch = next(main.data_generator(11, batch_size=4, nbatches=1))

        assert set(starts) == set(batch.src[:, 0].tolist())
