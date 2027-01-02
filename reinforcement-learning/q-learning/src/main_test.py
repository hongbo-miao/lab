import main
import numpy as np


class TestQLearning:
    def test_learns_shortest_path_to_goal(self) -> None:
        environment = main.TrainingEnvironment()

        q_table = main.train_q_table(
            environment,
            alpha=0.8,
            gamma=0.95,
            epsilon=0.1,
            episode_number=500,
        )

        assert main.evaluate_policy(environment, q_table, max_steps=10) == [0, 1, 2, 3]

    def test_evaluation_stops_when_policy_never_reaches_goal(self) -> None:
        environment = main.TrainingEnvironment()
        q_table = np.zeros((environment.n_states, environment.n_actions))

        assert main.evaluate_policy(environment, q_table, max_steps=5) == [0] * 6
