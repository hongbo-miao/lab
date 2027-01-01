from unittest.mock import MagicMock, create_autospec

import main
import pytest


class TestBuildPrompt:
    def test_asks_for_a_summary_of_the_post(self) -> None:
        prompt = main.build_prompt("POST: My dog ate my homework.\n\nTL;DR:")

        assert prompt[0]["role"] == "user"
        assert prompt[0]["content"].endswith("My dog ate my homework.")


class TestMain:
    def test_configures_and_runs_trainer(self, monkeypatch: pytest.MonkeyPatch) -> None:
        trainer_class = create_autospec(main.RLOOTrainer)
        trainer_class.return_value.evaluate.return_value = {
            "eval_rewards/Skywork-Reward-V2-Qwen3-0.6B/mean": 1.0,
        }
        monkeypatch.setattr(main, "load_dataset", MagicMock())
        monkeypatch.setattr(main, "RLOOTrainer", trainer_class)

        main.main()

        training_config = trainer_class.call_args.kwargs["args"]
        assert (
            training_config.per_device_train_batch_size
            > training_config.num_generations
        )
        assert trainer_class.call_args.kwargs["reward_funcs"] == main.REWARD_MODEL_NAME
        trainer_class.return_value.train.assert_called_once_with()
