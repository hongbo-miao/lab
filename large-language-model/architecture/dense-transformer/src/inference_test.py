import torch
from model.transformer import create_model

from inference import greedy_decode


class TestGreedyDecode:
    def test_greedy_decode_generates_tokens(self) -> None:
        model = create_model(
            source_vocabulary_size=11,
            target_vocabulary_size=11,
            embed_dim=16,
            num_layers=1,
            num_heads=2,
        )
        source = torch.tensor([[1, 2, 3, 4]])

        tokens = greedy_decode(
            model,
            source,
            torch.ones(1, 1, 4),
            max_len=5,
            start_symbol=1,
        )

        assert tokens.shape == (1, 5)
        assert tokens[0, 0] == 1
