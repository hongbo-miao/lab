import logging

import torch
import torch.nn.functional as F  # noqa: N812
from model.decoder import Decoder
from model.encoder import Encoder
from model.layers import EmbeddingsWithPositionalEncoding
from torch import Tensor, nn

logger = logging.getLogger(__name__)


class Generator(nn.Module):
    def __init__(self, embed_dim: int, vocabulary_size: int) -> None:
        super().__init__()
        self.final_proj = nn.Linear(embed_dim, vocabulary_size, bias=False)

    def forward(self, x: Tensor) -> Tensor:
        return F.log_softmax(self.final_proj(x), dim=-1)


class Transformer(nn.Module):
    def __init__(
        self,
        source_vocabulary_size: int,
        target_vocabulary_size: int,
        embed_dim: int,
        num_layers: int,
        num_heads: int,
        dropout: float = 0.1,
        pre_norm: bool = True,
        pe_type: str = "fixed",
    ) -> None:
        super().__init__()
        self.source_embed = EmbeddingsWithPositionalEncoding(
            source_vocabulary_size,
            embed_dim,
            dropout,
            pe_type,
        )
        self.target_embed = EmbeddingsWithPositionalEncoding(
            target_vocabulary_size,
            embed_dim,
            dropout,
            pe_type,
        )
        self.encoder = Encoder(embed_dim, num_layers, num_heads, dropout, pre_norm)
        self.decoder = Decoder(embed_dim, num_layers, num_heads, dropout, pre_norm)
        self.generator = Generator(embed_dim, target_vocabulary_size)
        self.post_init()

    def encode(self, src: Tensor, source_mask: Tensor | None) -> Tensor:
        return self.encoder(self.source_embed(src), source_mask)

    def decode(
        self,
        tgt: Tensor,
        memory: Tensor,
        source_mask: Tensor | None,
        target_mask: Tensor | None,
    ) -> Tensor:
        return self.decoder(self.target_embed(tgt), memory, source_mask, target_mask)

    def forward(
        self,
        src: Tensor,
        tgt: Tensor,
        source_mask: Tensor | None,
        target_mask: Tensor | None,
    ) -> Tensor:
        memory = self.encode(src, source_mask)
        return self.decode(tgt, memory, source_mask, target_mask)

    def post_init(self) -> None:
        self.generator.final_proj.weight = self.target_embed.embed.weight
        logger.info(
            "Source (encoder) and target (decoder) embedding weights are not tied by default.",
        )

    def tie_weights(self) -> None:
        self.source_embed.embed.weight = self.target_embed.embed.weight
        logger.info(
            "Source (encoder) and target (decoder) embedding weights are now tied.",
        )

    @property
    def device(self) -> torch.device:
        return next(self.parameters()).device


def create_model(
    source_vocabulary_size: int,
    target_vocabulary_size: int,
    embed_dim: int = 512,
    num_layers: int = 6,
    num_heads: int = 8,
    dropout: float = 0.1,
    pre_norm: bool = True,
    pe_type: str = "fixed",
    device: str | torch.device | None = None,
) -> Transformer:
    """Create and initialize a Transformer model."""
    model = Transformer(
        source_vocabulary_size,
        target_vocabulary_size,
        embed_dim,
        num_layers,
        num_heads,
        dropout,
        pre_norm,
        pe_type,
    )

    # Xavier uniform initialization
    for p in model.parameters():
        if p.dim() > 1:
            nn.init.xavier_uniform_(p)

    if device is not None:
        model = model.to(device)

    return model
