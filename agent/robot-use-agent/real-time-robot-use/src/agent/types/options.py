from dataclasses import dataclass


@dataclass(frozen=True)
class Options:
    """Switches for how the model runs. They never change what it learned."""

    remember_conversation: bool = True
    guess_and_check: bool = False  # one robot at a time
    temperature: float = 0  # 0 always takes the likeliest token
    max_answers: int = 5
    max_answer_tokens: int = 120
