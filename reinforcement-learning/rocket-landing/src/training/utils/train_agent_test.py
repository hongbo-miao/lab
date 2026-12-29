from environment.rocket_landing_environment import ACTION_SIZE, OBSERVATION_SIZE
from training.types.training_config import TrainingConfig
from training.utils.train_agent import train_agent


class TestTrainAgent:
    def test_trains_on_the_real_game(self) -> None:
        config = TrainingConfig(
            total_step_count=512,
            rocket_count=2,
            rollout_step_count=256,
            epoch_count=1,
            minibatch_size=64,
        )

        agent = train_agent(config)

        assert agent.num_timesteps == config.total_step_count
        assert agent.ep_info_buffer
        assert agent.observation_space.shape == (OBSERVATION_SIZE,)
        assert agent.action_space.shape == (ACTION_SIZE,)
