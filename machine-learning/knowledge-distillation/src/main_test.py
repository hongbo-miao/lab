from pathlib import Path

import main
import pytest
import torch
from dataset.types.digit_dataset import DigitDataset
from distillation.types.training_config import TrainingConfig


def create_fake_mnist(
    _directory: Path,
    device: torch.device,
    *,
    is_training: bool,
) -> DigitDataset:
    """Draw every digit as a bright row at its own height."""
    labels = torch.arange(200 if is_training else 50) % 10
    images = torch.zeros(len(labels), 1, 28, 28)
    images[torch.arange(len(labels)), 0, labels * 2 + 4] = 1
    return DigitDataset(images.to(device), labels.to(device))


class TestMain:
    def test_trains_teacher_and_students(
        self,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        caplog.set_level("INFO")
        monkeypatch.setattr(main, "load_mnist", create_fake_mnist)

        main.main(
            TrainingConfig(
                teacher_step_count=20,
                student_step_count=60,
                batch_size=32,
                temperatures=(4,),
                seeds=(0,),
            ),
        )

        lines = [record.getMessage() for record in caplog.records]
        assert (
            "All digits, student learns from labels: "
            "0 mistakes [0], recognizes 100.0% of the 3s"
        ) in lines
        assert (
            "No 3 in training, student learns from labels: "
            "5 mistakes [5], recognizes 0.0% of the 3s"
        ) in lines
        assert len(lines) == 9
