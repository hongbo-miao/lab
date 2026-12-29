import logging
from pathlib import Path

import torch
from dataset.types.digit_dataset import DigitDataset
from dataset.utils.load_mnist import load_mnist
from distillation.types.training_config import TrainingConfig
from distillation.utils.calculate_distillation_loss import calculate_distillation_loss
from distillation.utils.predict_logits import predict_logits
from distillation.utils.train_network import train_network
from networks.student_network import StudentNetwork
from networks.teacher_network import TeacherNetwork
from torch import nn
from torch.nn import functional

logger = logging.getLogger(__name__)

DATA_DIRECTORY = Path("data")
HIDDEN_DIGIT = 3


def get_device() -> torch.device:
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def count_parameters(network: nn.Module) -> int:
    return sum(parameter.numel() for parameter in network.parameters())


def train_teacher(dataset: DigitDataset, config: TrainingConfig) -> TeacherNetwork:
    teacher = TeacherNetwork().to(dataset.images.device)
    train_network(
        teacher,
        dataset.images,
        lambda logits, indices: functional.cross_entropy(
            logits,
            dataset.labels[indices],
        ),
        config.teacher_step_count,
        config.batch_size,
        config.max_learning_rate,
        should_shift_images=True,
    )
    return teacher


def train_student(
    dataset: DigitDataset,
    teacher_logits: torch.Tensor,
    temperature: float | None,
    config: TrainingConfig,
) -> StudentNetwork:
    """Learn from the teacher, or from the labels when there is no temperature."""
    student = StudentNetwork().to(dataset.images.device)

    def calculate_loss(logits: torch.Tensor, indices: torch.Tensor) -> torch.Tensor:
        if temperature is None:
            return functional.cross_entropy(logits, dataset.labels[indices])
        return calculate_distillation_loss(logits, teacher_logits[indices], temperature)

    train_network(
        student,
        dataset.images,
        calculate_loss,
        config.student_step_count,
        config.batch_size,
        config.max_learning_rate,
    )
    return student


def evaluate(network: nn.Module, dataset: DigitDataset) -> tuple[int, float]:
    """Count all mistakes, and measure how many of the hidden digits are recognized."""
    is_correct = predict_logits(network, dataset.images).argmax(dim=1) == dataset.labels
    is_hidden_digit = dataset.labels == HIDDEN_DIGIT
    return (
        int((~is_correct).sum()),
        is_correct[is_hidden_digit].float().mean().item(),
    )


def main(config: TrainingConfig) -> None:
    device = get_device()
    training_dataset = load_mnist(DATA_DIRECTORY, device, is_training=True)
    test_dataset = load_mnist(DATA_DIRECTORY, device, is_training=False)

    torch.manual_seed(42)
    logger.info(f"Training the teacher on {device}")
    teacher = train_teacher(training_dataset, config)
    mistake_count, _ = evaluate(teacher, test_dataset)
    logger.info(
        f"Teacher: {count_parameters(teacher):,} parameters, {mistake_count} mistakes",
    )
    logger.info(f"Student: {count_parameters(StudentNetwork()):,} parameters")

    first_logits = predict_logits(teacher, training_dataset.images[:1])[0]
    logger.info(f"What the teacher sees in a {training_dataset.labels[0].item()}:")
    for temperature in config.temperatures:
        probabilities = functional.softmax(first_logits / temperature, dim=0).tolist()
        description = ", ".join(
            f"{digit}: {probability:.2%}"
            for digit, probability in enumerate(probabilities)
        )
        logger.info(f"  Temperature {temperature}: {description}")

    for dataset_name, dataset in {
        "All digits": training_dataset,
        f"No {HIDDEN_DIGIT} in training": training_dataset.without_digit(HIDDEN_DIGIT),
    }.items():
        teacher_logits = predict_logits(teacher, dataset.images)
        for temperature in (None, *config.temperatures):
            mistake_counts = []
            hidden_digit_accuracies = []
            for seed in config.seeds:
                torch.manual_seed(seed)
                student = train_student(dataset, teacher_logits, temperature, config)
                mistake_count, hidden_digit_accuracy = evaluate(student, test_dataset)
                mistake_counts.append(mistake_count)
                hidden_digit_accuracies.append(hidden_digit_accuracy)
            source = (
                "labels"
                if temperature is None
                else f"teacher, temperature {temperature}"
            )
            logger.info(
                f"{dataset_name}, student learns from {source}: "
                f"{sum(mistake_counts) / len(config.seeds):.0f} mistakes {mistake_counts}, "
                f"recognizes {sum(hidden_digit_accuracies) / len(config.seeds):.1%} "
                f"of the {HIDDEN_DIGIT}s",
            )


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    main(TrainingConfig())
