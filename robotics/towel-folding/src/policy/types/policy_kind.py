from enum import StrEnum, auto


class PolicyKind(StrEnum):
    # Predicts one answer: the average of what the demonstrations did
    REGRESSION = auto()
    # Turns random noise into one of the things that the demonstrations did
    FLOW_MATCHING = auto()
