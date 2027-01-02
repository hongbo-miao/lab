import argparse
import logging
from pathlib import Path

import torch
from agent.model import BASE_MODEL, load_model, load_tokenizer
from evaluation.evaluate import evaluate
from evaluation.experiments import EXPERIMENTS
from evaluation.types.experiment import Experiment
from evaluation.utils.print_results import print_results
from evaluation.utils.save_learning_curve import save_learning_curve
from evaluation.utils.save_video import save_video
from robot.types.task_kind import TaskKind
from robot.utils.create_scene import create_scene
from training.copy_expert import copy_expert
from training.practice import practice
from training.types.practice_update import PracticeUpdate
from training.types.training_config import CopyConfig, PracticeConfig
from transformers import PreTrainedTokenizerBase

logger = logging.getLogger(__name__)

OUTPUT_DIRECTORY = Path("output")
VIDEO_SEED = 3_000_000


def get_model_path(
    tokenizer: PreTrainedTokenizerBase,
    experiment: Experiment,
    directory: Path,
    update_count: int,
) -> str:
    """Return the model for an experiment, and train it first if there is none yet."""
    if not experiment.has_copied:
        return BASE_MODEL
    copied_path = directory / f"{experiment.style}-copied"
    if not copied_path.exists():
        model = load_model()
        copy_expert(
            model,
            tokenizer,
            experiment.style,
            CopyConfig(example_count=600 if experiment.style.has_many_tasks else 300),
        )
        model.save_pretrained(copied_path)
    if not experiment.has_practiced:
        return str(copied_path)
    practiced_path = directory / f"{experiment.style}-practiced-{update_count}"
    if not practiced_path.exists():
        model = load_model(str(copied_path))
        updates: list[PracticeUpdate] = []

        def save_progress(update: PracticeUpdate) -> None:
            updates.append(update)
            save_learning_curve(
                updates,
                directory / f"{experiment.style}-learning-curve.png",
            )

        practice(
            model,
            tokenizer,
            experiment.style,
            experiment.options,
            PracticeConfig(
                update_count=update_count,
                batch_size=2 if experiment.style.has_many_tasks else 8,
            ),
            save_progress,
        )
        model.save_pretrained(practiced_path)
    return str(practiced_path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--seed",
        type=int,
        default=0,
        help="train again with other luck",
    )
    parser.add_argument("--updates", type=int, default=20, help="practice updates")
    subparsers = parser.add_subparsers(dest="command", required=True)
    film_parser = subparsers.add_parser("film", help="train if needed, then film")
    film_parser.add_argument(
        "names",
        nargs="*",
        help="before and after practice if left out",
    )
    evaluate_parser = subparsers.add_parser("evaluate", help="compare the experiments")
    evaluate_parser.add_argument("names", nargs="*", help="all if left out")
    arguments = parser.parse_args()
    unknown = set(arguments.names) - {experiment.name for experiment in EXPERIMENTS}
    if unknown:
        parser.error(f"unknown experiments: {', '.join(sorted(unknown))}")

    torch.manual_seed(arguments.seed)
    directory = OUTPUT_DIRECTORY / f"seed-{arguments.seed}"
    tokenizer = load_tokenizer()
    if arguments.command == "film":
        for experiment in EXPERIMENTS:
            if experiment.name not in (arguments.names or ("copy-expert", "practice")):
                continue
            model = load_model(
                get_model_path(tokenizer, experiment, directory, arguments.updates),
            )
            # Film towers, which were never practiced, if the model learned many tasks
            kind = (
                TaskKind.TALL_PLATE_TOWER
                if experiment.style.has_many_tasks
                else TaskKind.PLATE
            )
            episode = save_video(
                model,
                tokenizer,
                experiment,
                create_scene(VIDEO_SEED, kind),
                directory / f"{experiment.name}.gif",
            )
            logger.info(f"{experiment.name}: success {episode.success}")
        return
    first, *others = EXPERIMENTS
    chosen = [
        first,
        *(
            other
            for other in others
            if not arguments.names or other.name in arguments.names
        ),
    ]
    results = {}
    for experiment in chosen:
        model = load_model(
            get_model_path(tokenizer, experiment, directory, arguments.updates),
        )
        results[experiment.name] = evaluate(model, tokenizer, experiment)
        logger.info(f"{experiment.name}: {results[experiment.name]}")
    print_results(results)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    main()
