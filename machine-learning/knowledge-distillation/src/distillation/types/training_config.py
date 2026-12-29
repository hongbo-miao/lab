from dataclasses import dataclass


@dataclass(frozen=True)
class TrainingConfig:
    teacher_step_count: int = 3000
    student_step_count: int = 4000
    batch_size: int = 128
    max_learning_rate: float = 0.003
    temperatures: tuple[float, ...] = (1, 4, 20)
    seeds: tuple[int, ...] = (0, 1, 2)
