import numpy as np
from environment.rocket_landing_environment import RocketLandingEnvironment
from stable_baselines3 import PPO


def evaluate_agent(agent: PPO, episode_count: int, seed: int) -> float:
    """Fly every rocket once from a new start and return the share that landed."""
    environment = RocketLandingEnvironment(episode_count, seed)
    try:
        environment.reset()
        is_finished = np.zeros(episode_count, dtype=bool)
        landing_count = 0
        while not is_finished.all():
            actions, _ = agent.predict(
                environment.observations,
                deterministic=True,
            )
            _, _, dones, infos = environment.step(actions)
            for index in np.flatnonzero(dones & ~is_finished):
                landing_count += infos[index]["is_success"]
            is_finished |= dones
    finally:
        environment.close()
    return landing_count / episode_count
