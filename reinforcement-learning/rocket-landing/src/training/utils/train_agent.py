import torch
from environment.rocket_landing_environment import RocketLandingEnvironment
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import VecMonitor
from training.types.training_config import TrainingConfig


def train_agent(config: TrainingConfig) -> PPO:
    # The network is so small that more threads only slow it down
    torch.set_num_threads(1)
    environment = VecMonitor(RocketLandingEnvironment(config.rocket_count, config.seed))
    try:
        agent = PPO(
            "MlpPolicy",
            environment,
            learning_rate=lambda remaining: config.learning_rate * remaining,
            n_steps=config.rollout_step_count,
            batch_size=config.minibatch_size,
            n_epochs=config.epoch_count,
            gamma=config.discount_factor,
            policy_kwargs={"log_std_init": -0.5},
            seed=config.seed,
            device="cpu",
            verbose=1,
        )
        agent.learn(config.total_step_count, log_interval=10)
    finally:
        environment.close()
    return agent
