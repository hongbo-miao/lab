import statistics
from dataclasses import replace

from agent.episode import Episode
from agent.guesser import Guesser
from agent.play import play
from agent.types.style import Style
from evaluation.types.evaluation_result import EvaluationResult
from evaluation.types.experiment import Experiment
from evaluation.utils.looked_twice import looked_twice
from robot.utils.create_scene import create_scene
from training.utils.create_examples import create_examples
from transformers import PreTrainedModel, PreTrainedTokenizerBase

# Far away from the seeds of the examples and of the practice
FIRST_TEST_SEED = 2_000_000
TEST_COUNT = 100
SPEED_TEST_COUNT = 10


def evaluate(
    model: PreTrainedModel,
    tokenizer: PreTrainedTokenizerBase,
    experiment: Experiment,
) -> EvaluationResult:
    """Measure the success on many new tasks, and the speed with one robot at a time."""
    options = experiment.options
    guesser = None
    if options.guess_and_check:
        guesser = Guesser(create_examples(tokenizer, experiment.style, 100))
    episodes = create_test_episodes(tokenizer, experiment.style, TEST_COUNT)
    if guesser:
        for episode in episodes:
            play(model, tokenizer, [episode], options, guesser)
    else:
        play(model, tokenizer, episodes, options)

    # Taking the likeliest token can hide a damaged model, sampling can't
    sampled_episodes = create_test_episodes(tokenizer, experiment.style, TEST_COUNT)
    play(model, tokenizer, sampled_episodes, replace(options, temperature=1))

    speed_episodes = create_test_episodes(tokenizer, experiment.style, SPEED_TEST_COUNT)
    for episode in speed_episodes:
        play(model, tokenizer, [episode], options, guesser)
    return EvaluationResult(
        success_rate=statistics.mean(episode.success for episode in episodes),
        sampled_success_rate=statistics.mean(
            episode.success for episode in sampled_episodes
        ),
        look_twice_rate=statistics.mean(looked_twice(episode) for episode in episodes),
        answers_per_task=statistics.mean(len(episode.answers) for episode in episodes),
        tokens_per_task=statistics.mean(
            sum(episode.conversation.is_answer) for episode in episodes
        ),
        seconds_per_answer=statistics.median(
            seconds
            for episode in speed_episodes
            for seconds in episode.decision_seconds
        ),
        seconds_per_task=statistics.median(
            sum(episode.decision_seconds) for episode in speed_episodes
        ),
    )


def create_test_episodes(
    tokenizer: PreTrainedTokenizerBase,
    style: Style,
    count: int,
) -> list[Episode]:
    return [
        Episode(tokenizer, create_scene(seed), style, seed)
        for seed in range(FIRST_TEST_SEED, FIRST_TEST_SEED + count)
    ]
