from enum import StrEnum


class Style(StrEnum):
    """How the expert writes its examples, and so how the model learns to answer."""

    SHORT = "short"
    ONE_MOVE = "one-move"
    LONG_THINKING = "long-thinking"
    OWN_MATH = "own-math"
