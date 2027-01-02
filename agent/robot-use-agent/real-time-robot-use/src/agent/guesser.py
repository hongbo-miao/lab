from collections import Counter, defaultdict

from agent.conversation import Conversation

CONTEXT_LENGTHS = (6, 4, 2)


class Guesser:
    """Guesses the next tokens by looking up what the expert wrote after the same few tokens."""

    def __init__(self, examples: list[Conversation], guess_length: int = 16) -> None:
        self._guess_length = guess_length
        counts: dict[tuple[int, ...], Counter[int]] = defaultdict(Counter)
        for example in examples:
            tokens = example.tokens
            for index, is_answer in enumerate(example.is_answer):
                if is_answer:
                    for length in CONTEXT_LENGTHS:
                        counts[tuple(tokens[index - length : index])][
                            tokens[index]
                        ] += 1
        self._next_token = {
            context: counter.most_common(1)[0][0] for context, counter in counts.items()
        }

    def guess(self, tokens: list[int]) -> list[int]:
        recent = tokens[-max(CONTEXT_LENGTHS) :]
        guesses: list[int] = []
        while len(guesses) < self._guess_length:
            token = self._look_up(recent)
            if token is None:
                break
            guesses.append(token)
            recent = [*recent[1:], token]
        return guesses

    def _look_up(self, recent: list[int]) -> int | None:
        for length in CONTEXT_LENGTHS:
            token = self._next_token.get(tuple(recent[-length:]))
            if token is not None:
                return token
        return None
