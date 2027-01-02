from transformers import PreTrainedTokenizerBase


class Conversation:
    """The tokens of one episode, and which of them the model wrote."""

    def __init__(
        self,
        tokenizer: PreTrainedTokenizerBase,
        system_prompt: str,
        task: str,
    ) -> None:
        self._tokenizer = tokenizer
        self.tokens: list[int] = []
        self.is_answer: list[bool] = []
        self._add(
            f"<|im_start|>system\n{system_prompt}<|im_end|>\n"
            f"<|im_start|>user\n{task}<|im_end|>\n<|im_start|>assistant\n",
        )

    def add_answer(self, tokens: list[int]) -> None:
        self.tokens += tokens
        self.is_answer += [True] * len(tokens)

    def add_answer_text(self, text: str) -> None:
        self.add_answer(
            self._tokenizer.encode(f"{text}<|im_end|>", add_special_tokens=False),
        )

    def add_result(self, result: str) -> None:
        """Add what the robot answered, and ask for the next answer."""
        self._add(
            f"\n<|im_start|>user\n{result}<|im_end|>\n<|im_start|>assistant\n",
        )

    def _add(self, text: str) -> None:
        tokens = self._tokenizer.encode(text, add_special_tokens=False)
        self.tokens += tokens
        self.is_answer += [False] * len(tokens)
