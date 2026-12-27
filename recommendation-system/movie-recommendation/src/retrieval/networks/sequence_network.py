import torch
from torch import nn
from torch.nn import functional


class SequenceNetwork(nn.Module):
    """
    Read a history like a sentence and predict the next movie like the next word.

    This is SASRec: https://arxiv.org/abs/1808.09781
    """

    def __init__(
        self,
        movie_count: int,
        dimension: int = 128,
        layer_count: int = 2,
        head_count: int = 4,
        maximum_length: int = 100,
        dropout: float = 0.3,
    ) -> None:
        super().__init__()
        self.maximum_length = maximum_length
        self.padding_index = movie_count
        self.movie_embedding = nn.Embedding(
            movie_count + 1,
            dimension,
            padding_idx=self.padding_index,
        )
        self.position_embedding = nn.Embedding(maximum_length, dimension)
        nn.init.normal_(self.movie_embedding.weight, std=0.02)
        nn.init.normal_(self.position_embedding.weight, std=0.02)
        self.dropout = nn.Dropout(dropout)
        self.layers = nn.ModuleList(
            TransformerLayer(dimension, head_count, dropout) for _ in range(layer_count)
        )
        self.norm = nn.LayerNorm(dimension)

    @property
    def movie_vectors(self) -> torch.Tensor:
        return self.movie_embedding.weight[: self.padding_index]

    def forward(self, histories: torch.Tensor) -> torch.Tensor:
        """Create one taste vector after each movie of each history."""
        positions = torch.arange(histories.shape[1], device=histories.device)
        hidden = self.movie_embedding(histories) + self.position_embedding(positions)
        hidden = self.dropout(hidden)
        for layer in self.layers:
            hidden = layer(hidden)
        return self.norm(hidden)

    @torch.inference_mode()
    def score_movies(self, histories: list[torch.Tensor]) -> torch.Tensor:
        self.eval()
        device = self.movie_vectors.device
        recent_histories = [history[-self.maximum_length :] for history in histories]
        lengths = torch.tensor([len(history) for history in recent_histories])
        taste_vectors = self(self.pad_histories(recent_histories).to(device))
        last_taste_vectors = taste_vectors[torch.arange(len(histories)), lengths - 1]
        return (last_taste_vectors @ self.movie_vectors.T).cpu()

    def pad_histories(self, histories: list[torch.Tensor]) -> torch.Tensor:
        return nn.utils.rnn.pad_sequence(
            histories,
            batch_first=True,
            padding_value=self.padding_index,
        )


class TransformerLayer(nn.Module):
    def __init__(self, dimension: int, head_count: int, dropout: float) -> None:
        super().__init__()
        self.head_count = head_count
        self.attention_norm = nn.LayerNorm(dimension)
        self.query_key_value = nn.Linear(dimension, 3 * dimension)
        self.attention_output = nn.Linear(dimension, dimension)
        self.feed_forward = nn.Sequential(
            nn.LayerNorm(dimension),
            nn.Linear(dimension, 4 * dimension),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(4 * dimension, dimension),
        )
        self.dropout = nn.Dropout(dropout)

    def forward(self, hidden: torch.Tensor) -> torch.Tensor:
        batch_size, length, dimension = hidden.shape
        query, key, value = (
            self.query_key_value(self.attention_norm(hidden))
            .view(batch_size, length, 3, self.head_count, -1)
            .permute(2, 0, 3, 1, 4)
        )
        # Causal means that each movie sees only the movies before it
        attended = functional.scaled_dot_product_attention(
            query,
            key,
            value,
            is_causal=True,
        )
        attended = attended.transpose(1, 2).reshape(batch_size, length, dimension)
        hidden = hidden + self.dropout(self.attention_output(attended))
        return hidden + self.dropout(self.feed_forward(hidden))
