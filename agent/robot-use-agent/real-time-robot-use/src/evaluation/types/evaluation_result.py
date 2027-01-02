from dataclasses import dataclass

from robot.types.task_kind import TaskKind


@dataclass(frozen=True)
class EvaluationResult:
    success_rate: float
    sampled_success_rate: float
    look_twice_rate: float
    answers_per_task: float
    tokens_per_task: float
    seconds_per_answer: float
    seconds_per_task: float
    success_rate_by_new_kind: dict[TaskKind, float]
