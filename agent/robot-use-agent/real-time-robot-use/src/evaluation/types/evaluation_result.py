from dataclasses import dataclass


@dataclass(frozen=True)
class EvaluationResult:
    success_rate: float
    sampled_success_rate: float
    look_twice_rate: float
    answers_per_task: float
    tokens_per_task: float
    seconds_per_answer: float
    seconds_per_task: float
