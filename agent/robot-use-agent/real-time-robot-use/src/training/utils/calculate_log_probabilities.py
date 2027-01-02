import torch
from agent.conversation import Conversation
from transformers import PreTrainedModel


def calculate_log_probabilities(
    model: PreTrainedModel,
    conversations: list[Conversation],
) -> tuple[torch.Tensor, torch.Tensor]:
    """Return how likely the model finds each token, and which tokens are answers."""
    device = model.device
    width = max(len(conversation.tokens) for conversation in conversations)
    tokens = torch.zeros((len(conversations), width), dtype=torch.long, device=device)
    mask = torch.zeros_like(tokens)
    is_answer = torch.zeros_like(tokens, dtype=torch.bool)
    for row, conversation in enumerate(conversations):
        length = len(conversation.tokens)
        tokens[row, :length] = torch.tensor(conversation.tokens, device=device)
        mask[row, :length] = 1
        is_answer[row, :length] = torch.tensor(conversation.is_answer, device=device)
    with torch.autocast(device.type, dtype=torch.bfloat16):
        logits = model(input_ids=tokens, attention_mask=mask, use_cache=False).logits
    # The model guesses each token from the ones before it
    log_probabilities = torch.log_softmax(logits[:, :-1].float(), dim=-1)
    chosen = log_probabilities.gather(2, tokens[:, 1:, None])[..., 0]
    return chosen, is_answer[:, 1:]
