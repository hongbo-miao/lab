from unittest.mock import MagicMock, create_autospec

import main
import pytest
from transformers import training_args


class TestComputeReward:
    def test_scores_answers(self) -> None:
        rewards = main.compute_reward(
            completions=["So #### 8", "It is 8", "8 is not 18", "No idea"],
            answer=["#### 8"] * 4,
        )

        assert rewards == [1.0, 0.5, -0.5, -1.0]

    def test_reads_differently_written_numbers(self) -> None:
        rewards = main.compute_reward(
            completions=["#### $1,080.", "#### 1,090", "#### 2.00"],
            answer=["#### 1,080", "#### 1,080", "#### 2"],
        )

        assert rewards == [1.0, -0.5, 1.0]


class TestComputeAccuracy:
    def test_counts_only_right_answers_in_right_format(self) -> None:
        accuracies = main.compute_accuracy(
            completions=["So #### 8", "It is 8", "#### 9"],
            answer=["#### 8"] * 3,
        )

        assert accuracies == [1.0, 0.0, 0.0]


class TestMain:
    def test_configures_and_runs_trainer(self, monkeypatch: pytest.MonkeyPatch) -> None:
        trainer_class = create_autospec(main.GRPOTrainer)
        monkeypatch.setattr(training_args, "is_torch_bf16_gpu_available", lambda: True)
        monkeypatch.setattr(main, "AutoModelForCausalLM", MagicMock())
        monkeypatch.setattr(main, "AutoTokenizer", MagicMock())
        monkeypatch.setattr(main, "load_dataset", MagicMock())
        monkeypatch.setattr(main, "GRPOTrainer", trainer_class)

        main.main()

        assert trainer_class.call_args.kwargs["args"].num_generations == 8
        assert trainer_class.call_args.kwargs["reward_funcs"] == [
            main.compute_reward,
            main.compute_accuracy,
        ]
        trainer_class.return_value.train.assert_called_once_with()
