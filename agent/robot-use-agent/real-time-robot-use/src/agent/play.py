import time

import torch
from agent.episode import Episode
from agent.guesser import Guesser
from agent.types.options import Options
from transformers import DynamicCache, PreTrainedModel, PreTrainedTokenizerBase


@torch.inference_mode()
def play(
    model: PreTrainedModel,
    tokenizer: PreTrainedTokenizerBase,
    episodes: list[Episode],
    options: Options,
    guesser: Guesser | None = None,
) -> None:
    """Play episodes together, so that the model answers all of them in one batch."""
    active = episodes
    cache, seen_mask = DynamicCache(), None
    unread = [list(episode.conversation.tokens) for episode in active]
    for _ in range(options.max_answers):
        start = time.perf_counter()
        if guesser:
            (episode,) = active
            answers = [
                write_answer_with_guesses(
                    model,
                    tokenizer.eos_token_id,
                    episode.conversation.tokens,
                    cache,
                    guesser,
                    options,
                ),
            ]
        else:
            answers, seen_mask = write_answers(
                model,
                tokenizer.eos_token_id,
                unread,
                cache,
                seen_mask,
                options,
            )
        seconds = time.perf_counter() - start
        still_active = []
        for index, (episode, answer) in enumerate(zip(active, answers, strict=True)):
            episode.decision_seconds.append(seconds)
            token_count = len(episode.conversation.tokens)
            episode.conversation.add_answer(answer)
            episode.act(tokenizer.decode(answer, skip_special_tokens=True))
            if not episode.simulator.over:
                still_active.append(index)
                # The last token of an answer was written but not read yet
                unread[index] = episode.conversation.tokens[
                    token_count + len(answer) - 1 :
                ]
        if not still_active:
            break
        active = [active[index] for index in still_active]
        if guesser:
            continue
        if options.remember_conversation and seen_mask is not None:
            unread = [unread[index] for index in still_active]
            rows = torch.tensor(still_active, device=model.device)
            cache.batch_select_indices(rows)
            seen_mask = seen_mask[rows]
        else:
            unread = [list(episode.conversation.tokens) for episode in active]
            cache, seen_mask = DynamicCache(), None


def write_answers(
    model: PreTrainedModel,
    end_token: int,
    unread: list[list[int]],
    cache: DynamicCache,
    seen_mask: torch.Tensor | None,
    options: Options,
) -> tuple[list[list[int]], torch.Tensor]:
    """Read the new tokens of every conversation, then write one answer for each."""
    device = model.device
    width = max(len(tokens) for tokens in unread)
    inputs = torch.tensor(
        [[0] * (width - len(tokens)) + tokens for tokens in unread],
        device=device,
    )
    new_mask = torch.tensor(
        [[0] * (width - len(tokens)) + [1] * len(tokens) for tokens in unread],
        device=device,
    )
    mask = new_mask if seen_mask is None else torch.cat([seen_mask, new_mask], dim=1)
    answers: list[list[int]] = [[] for _ in unread]
    writing = torch.ones(len(unread), dtype=torch.bool, device=device)
    for _ in range(options.max_answer_tokens):
        positions = (mask.cumsum(dim=1) - 1).clamp(min=0)[:, -inputs.shape[1] :]
        logits = model(
            input_ids=inputs,
            attention_mask=mask,
            position_ids=positions,
            cache=cache,
            use_cache=True,
            logits_to_keep=1,
        ).logits[:, -1]
        tokens = choose_tokens(logits, options.temperature)
        for index, (token, is_writing) in enumerate(
            zip(tokens.tolist(), writing.tolist(), strict=True),
        ):
            if is_writing:
                answers[index].append(token)
        writing = writing & (tokens != end_token)
        if not writing.any():
            break
        inputs = tokens[:, None]
        mask = torch.cat([mask, writing[:, None].long()], dim=1)
    # An answer that stops at the limit has a last token that the cache has not read
    return answers, mask[:, : cache.get_seq_length()]


def write_answer_with_guesses(
    model: PreTrainedModel,
    end_token: int,
    conversation: list[int],
    cache: DynamicCache,
    guesser: Guesser,
    options: Options,
) -> list[int]:
    """Guess several tokens, let the model check all of them at once, and keep the right ones."""
    answer: list[int] = []
    while len(answer) < options.max_answer_tokens:
        tokens = conversation + answer
        unread = tokens[cache.get_seq_length() :]
        guesses = guesser.guess(tokens)
        logits = model(
            input_ids=torch.tensor([unread + guesses], device=model.device),
            cache=cache,
            use_cache=True,
            logits_to_keep=len(guesses) + 1,
        ).logits[0]
        # What the model would write after each guess, and one more token after the last
        choices = logits.argmax(dim=-1).tolist()
        right_count = 0
        while (
            right_count < len(guesses) and guesses[right_count] == choices[right_count]
        ):
            right_count += 1
        room = options.max_answer_tokens - len(answer)
        new_tokens = choices[: min(right_count + 1, room)]
        if end_token in new_tokens:
            new_tokens = new_tokens[: new_tokens.index(end_token) + 1]
        answer += new_tokens
        # Forget the wrong guesses. The last new token was written but not read yet
        wrong_count = cache.get_seq_length() - (len(tokens) + len(new_tokens) - 1)
        if wrong_count:
            cache.crop(-wrong_count)
        if answer[-1] == end_token:
            break
    return answer


def choose_tokens(logits: torch.Tensor, temperature: float) -> torch.Tensor:
    if temperature == 0:
        return logits.argmax(dim=-1)
    probabilities = torch.softmax(logits / temperature, dim=-1)
    return torch.multinomial(probabilities, num_samples=1)[:, 0]
