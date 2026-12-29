import torch
from torch.nn import functional


def calculate_distillation_loss(
    student_logits: torch.Tensor,
    teacher_logits: torch.Tensor,
    temperature: float,
) -> torch.Tensor:
    kl_divergence = functional.kl_div(
        functional.log_softmax(student_logits / temperature, dim=1),
        functional.softmax(teacher_logits / temperature, dim=1),
        reduction="batchmean",
    )
    # Gradients shrink by the temperature squared, so scale them back
    return kl_divergence * temperature**2
