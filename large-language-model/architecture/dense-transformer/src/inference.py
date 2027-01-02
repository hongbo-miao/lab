import torch
from model.attention import create_causal_mask
from model.transformer import Transformer
from torch import Tensor


@torch.inference_mode()
def greedy_decode(
    model: Transformer,
    src: Tensor,
    source_mask: Tensor,
    max_len: int,
    start_symbol: int,
) -> Tensor:
    """Perform greedy decoding."""
    model.eval()
    memory = model.encode(src, source_mask)
    ys = torch.zeros(1, 1).fill_(start_symbol).type_as(src.data)
    for _i in range(max_len - 1):
        causal_mask = create_causal_mask(ys.size(1)).type_as(src.data)
        out = model.decode(ys, memory, source_mask, causal_mask)
        prob = model.generator(out[:, -1])
        _, next_word = torch.max(prob, dim=1)
        next_word = next_word.data[0]
        ys = torch.cat(
            [ys, torch.zeros(1, 1).type_as(src.data).fill_(next_word)],
            dim=1,
        )
    return ys
