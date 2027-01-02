from evaluation.types.evaluation_result import EvaluationResult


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
