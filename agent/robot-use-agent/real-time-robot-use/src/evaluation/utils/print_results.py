from evaluation.types.evaluation_result import EvaluationResult
from robot.types.task_kind import NEW_KINDS


def print_results(results: dict[str, EvaluationResult]) -> None:
    print(  # noqa: T201
        "| Experiment | Success | Success, sampled | Measured twice | Answers | Tokens | Time per answer | Time per task |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    )
    for name, result in results.items():
        print(  # noqa: T201
            f"| `{name}` | {result.success_rate:.0%} | {result.sampled_success_rate:.0%} | {result.look_twice_rate:.0%} "
            f"| {result.answers_per_task:.1f} | {result.tokens_per_task:.0f} "
            f"| {result.seconds_per_answer:.2f} s | {result.seconds_per_task:.2f} s |",
        )
    many_task_results = {
        name: result
        for name, result in results.items()
        if result.success_rate_by_new_kind
    }
    if not many_task_results:
        return
    print(  # noqa: T201
        f"\n| Experiment | Practiced kinds | {' | '.join(NEW_KINDS)} |\n"
        f"| --- | --- |{' --- |' * len(NEW_KINDS)}",
    )
    for name, result in many_task_results.items():
        rates = [result.success_rate, *result.success_rate_by_new_kind.values()]
        print(f"| `{name}` | {' | '.join(f'{rate:.0%}' for rate in rates)} |")  # noqa: T201
