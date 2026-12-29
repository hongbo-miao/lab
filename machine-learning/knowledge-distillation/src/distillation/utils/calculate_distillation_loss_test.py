import pytest
import torch
from distillation.utils.calculate_distillation_loss import calculate_distillation_loss


class TestCalculateDistillationLoss:
    def test_is_zero_when_student_matches_teacher(self) -> None:
        logits = torch.tensor([[4.0, 1.0, -2.0]])
        # Adding the same number to every logit does not change the probabilities
        loss = calculate_distillation_loss(logits + 5, logits, temperature=4)
        assert loss.item() == pytest.approx(0, abs=1e-5)

    def test_notices_wrong_order_of_unlikely_classes(self) -> None:
        teacher_logits = torch.tensor([[10.0, 2.0, -2.0]])
        student_logits = torch.tensor([[10.0, -2.0, 2.0]])
        cold_loss = calculate_distillation_loss(student_logits, teacher_logits, 1)
        warm_loss = calculate_distillation_loss(student_logits, teacher_logits, 4)
        assert warm_loss > 100 * cold_loss
