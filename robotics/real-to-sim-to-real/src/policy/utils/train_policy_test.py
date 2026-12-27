import numpy as np
from evaluation.utils.evaluate_policy import evaluate_policy
from policy.types.training_config import TrainingConfig
from policy.utils.train_policy import train_policy
from task.push_task import PushTask
from task.types.camera import Camera
from task.types.conditions import Conditions
from world.mujoco_world import MujocoWorld
from world.types.physics import Physics


class TestTrainPolicy:
    def test_gets_closer_with_practice(self) -> None:
        conditions = [Conditions(Physics(friction=0.2), Camera())] * 64
        policy = train_policy(
            conditions,
            TrainingConfig(iteration_count=5, batch_size=256),
        )
        with MujocoWorld([item.physics for item in conditions], 2) as world:
            task = PushTask(
                world,
                [item.camera for item in conditions],
                np.random.default_rng(0),
            )
            distances_m = evaluate_policy(policy, task)

        # Without a push, a puck is about 90 cm from its target
        assert np.median(distances_m) < 0.8
