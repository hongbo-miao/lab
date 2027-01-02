import math

import torch
import torch.nn.functional as F  # noqa: N812
from torch import Tensor, nn


def create_fixed_positional_encoding(dim: int, max_len: int = 5000) -> Tensor:
    pe = torch.zeros(max_len, dim)
    position = torch.arange(0, max_len).unsqueeze(1)
    div_term = torch.exp(
        torch.arange(0, dim, 2) * -(math.log(10000.0) / dim),
    )
    pe[:, 0::2] = torch.sin(position * div_term)
    pe[:, 1::2] = torch.cos(position * div_term)
    return pe.unsqueeze(0).requires_grad_(requires_grad=False)


class EmbeddingsWithPositionalEncoding(nn.Module):
    def __init__(
        self,
        vocabulary_size: int,
        dim: int,
        dropout: float = 0.1,
        pe_type: str = "fixed",
        max_len: int = 50000,
    ) -> None:
        super().__init__()
        self.embed = nn.Embedding(vocabulary_size, dim)
        self.dim = dim

        if pe_type == "fixed":
            pe = create_fixed_positional_encoding(dim, max_len)
            self.register_buffer("pe", pe)
        else:
            self.pe = nn.Parameter(torch.zeros(1, max_len, dim))

        self.dropout = nn.Dropout(dropout)

    def forward(self, x: Tensor) -> Tensor:
        """
        Forward pass for embeddings with positional encoding.

        Args:
            x: Tensor, shape (batch_size, seq_len).

        """
        token_embedding = self.embed(x) * math.sqrt(self.dim)
        positional_encoding = self.pe[:, : x.size(1)]
        return self.dropout(token_embedding + positional_encoding)


class LayerNorm(nn.Module):
    def __init__(self, dim: int, eps: float = 1e-5) -> None:
        super().__init__()
        self.weight = nn.Parameter(torch.ones(dim))
        self.bias = nn.Parameter(torch.zeros(dim))
        self.eps = eps

    def forward(self, x: Tensor) -> Tensor:
        mean = x.mean(-1, keepdim=True)
        std = x.std(-1, keepdim=True)
        return self.weight * (x - mean) / (std + self.eps) + self.bias


class FeedForward(nn.Module):
    def __init__(self, embed_dim: int, dropout: float = 0.0, bias: bool = True) -> None:
        super().__init__()
        self.linear1 = nn.Linear(embed_dim, 4 * embed_dim, bias=bias)
        self.linear2 = nn.Linear(4 * embed_dim, embed_dim, bias=bias)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: Tensor) -> Tensor:
        x = self.linear1(x)
        x = F.relu(x)
        x = self.dropout(x)
        return self.linear2(x)
