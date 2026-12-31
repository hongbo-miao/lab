"""Score the note assistant, then compare it question by question with a saved baseline."""

import argparse
import json
import logging
import sys
from pathlib import Path

import inspect_ai
from inspect_ai import Task, task
from inspect_ai.log import EvalLog
from inspect_ai.model import GenerateConfig, get_model
from note_assistant import PROMPTS, note_assistant
from questions import NOTES, QUESTIONS
from scorers import note_scorer

logger = logging.getLogger(__name__)

MODEL_SERVER_URL = "http://127.0.0.1:8080/v1"
BASELINE_PATH = Path("baseline.json")
CONCURRENCY = 4


@task
def note_evaluation(prompt: str) -> Task:
    return Task(
        dataset=QUESTIONS,
        solver=note_assistant(prompt, NOTES),
        scorer=note_scorer(),
        message_limit=30,
        config=GenerateConfig(
            temperature=0,
            max_tokens=512,
            max_connections=CONCURRENCY,
            extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        ),
    )


def read_results(log: EvalLog) -> dict[str, dict[str, bool]]:
    """Return the checks of every question."""
    if log.status != "success":
        message = f"The evaluation did not finish: {log.error}"
        raise RuntimeError(message)
    return {
        str(sample.id): {
            name: bool(value)
            for name, value in sample.scores["note_scorer"].value.items()
        }
        for sample in log.samples or []
    }


def compare(
    baseline: dict[str, bool],
    current: dict[str, bool],
) -> tuple[list[str], list[str]]:
    """Return the questions that broke and the ones that were fixed."""
    shared = baseline.keys() & current.keys()
    broken = sorted(name for name in shared if baseline[name] and not current[name])
    fixed = sorted(name for name in shared if current[name] and not baseline[name])
    return broken, fixed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt", choices=PROMPTS, default="short")
    parser.add_argument("--model", choices=["small", "large"], default="small")
    parser.add_argument("--save-baseline", action="store_true")
    args = parser.parse_args()

    model = get_model(
        f"openai-api/local/{args.model}",
        base_url=MODEL_SERVER_URL,
        api_key="local",
    )
    [log] = inspect_ai.eval(
        note_evaluation(args.prompt),
        model=model,
        max_samples=CONCURRENCY,
        log_dir="output/logs",
    )
    # Inspect AI sets up its own logging, so replace it after the run
    logging.basicConfig(level=logging.INFO, format="%(message)s", force=True)
    results = read_results(log)
    passed = {name: checks["passed"] for name, checks in results.items()}

    for name, checks in results.items():
        failed = [check for check, is_right in checks.items() if not is_right]
        if failed:
            logger.info(f"Failed {name}: {', '.join(failed[1:])}")
    logger.info(f"Passed {sum(passed.values())} of {len(passed)}")

    if args.save_baseline:
        BASELINE_PATH.write_text(json.dumps(passed, indent=2) + "\n")
        return
    baseline = json.loads(BASELINE_PATH.read_text())
    broken, fixed = compare(baseline, passed)
    logger.info(f"Fixed since the baseline: {', '.join(fixed) or 'none'}")
    logger.info(f"Broken since the baseline: {', '.join(broken) or 'none'}")
    if len(broken) > len(fixed):
        sys.exit("The assistant got worse")


if __name__ == "__main__":
    main()
