import torch
from rsl_rl.env import VecEnv
from task.push_task import ACTION_SIZE, PUSH_STEP_COUNT, PushTask
from tensordict import TensorDict


class PushEnv(VecEnv):
    """Connects the task to RSL-RL. All tables start and finish a push at the same time."""

    def __init__(self, task: PushTask) -> None:
        self.task = task
        self.num_envs = task.world.count
        self.num_actions = ACTION_SIZE
        self.max_episode_length = PUSH_STEP_COUNT
        self.device = task.world.device
        self.cfg = {}
        self.distances_m = torch.zeros(self.num_envs, device=self.device)
        self._start()

    def get_observations(self) -> TensorDict:
        return TensorDict({"policy": self.observations}, batch_size=[self.num_envs])

    def step(
        self,
        actions: torch.Tensor,
    ) -> tuple[TensorDict, torch.Tensor, torch.Tensor, dict]:
        self.observations = self.task.step(actions)
        self.episode_length_buf = self.episode_length_buf + 1
        rewards = torch.zeros(self.num_envs, device=self.device)
        is_done = self.task.step_index == PUSH_STEP_COUNT
        if is_done:
            self.distances_m = self.task.wait()
            rewards = calculate_rewards(self.distances_m)
            self._start()
        dones = torch.full((self.num_envs,), is_done, device=self.device)
        return self.get_observations(), rewards.float(), dones.long(), {}

    def _start(self) -> None:
        self.observations = self.task.reset()
        self.episode_length_buf = torch.zeros(
            self.num_envs,
            dtype=torch.long,
            device=self.device,
        )


def calculate_rewards(distances_m: torch.Tensor) -> torch.Tensor:
    """Closer is better, and the last few centimeters count extra."""
    return (-distances_m / 0.1).exp() - distances_m
