import math
import socket
import subprocess
from pathlib import Path

import numpy as np
from gymnasium import spaces
from stable_baselines3.common.vec_env import VecEnv

GAME_DIRECTORY = Path(__file__).parents[2] / "game"
CONNECTION_TIMEOUT_SECONDS = 60
OBSERVATION_SIZE = 15
ACTION_SIZE = 3
RESULT_SIZE = 3  # Reward, is done, is landed


class RocketLandingEnvironment(VecEnv):
    """Many rockets in one Godot process, connected over TCP."""

    render_mode = None

    def __init__(self, rocket_count: int, seed: int) -> None:
        super().__init__(
            rocket_count,
            spaces.Box(-np.inf, np.inf, (OBSERVATION_SIZE,), np.float32),
            spaces.Box(-1.0, 1.0, (ACTION_SIZE,), np.float32),
        )
        with socket.create_server(("127.0.0.1", 0)) as server:
            server.settimeout(CONNECTION_TIMEOUT_SECONDS)
            port = server.getsockname()[1]
            # A fixed frame rate without a window runs as fast as the CPU allows
            self.process = subprocess.Popen(  # noqa: S603
                [  # noqa: S607
                    "godot",
                    "--headless",
                    "--path",
                    str(GAME_DIRECTORY),
                    "--fixed-fps",
                    "60",
                    "--",
                    f"--port={port}",
                    f"--arena-count={rocket_count}",
                    f"--seed={seed}",
                ],
                stdout=subprocess.DEVNULL,
            )
            self.connection, _ = server.accept()
        self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.stream = self.connection.makefile("rb")
        self.observations, _ = self._receive()

    def reset(self) -> np.ndarray:
        """Return the current observations, because Godot restarts finished rockets by itself."""
        return self.observations

    def step_async(self, actions: np.ndarray) -> None:
        self.connection.sendall(actions.astype("<f4").tobytes())

    def step_wait(
        self,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[dict[str, bool]]]:
        self.observations, results = self._receive()
        rewards, dones, landings = results.T
        infos = [{"is_success": bool(is_landed)} for is_landed in landings]
        return self.observations, rewards, dones.astype(bool), infos

    def close(self) -> None:
        self.stream.close()
        self.connection.close()
        self.process.wait()

    def _receive(self) -> tuple[np.ndarray, np.ndarray]:
        shape = (self.num_envs, OBSERVATION_SIZE + RESULT_SIZE)
        data = self.stream.read(math.prod(shape) * 4)
        values = np.frombuffer(data, dtype="<f4").reshape(shape).copy()
        return values[:, :OBSERVATION_SIZE], values[:, OBSERVATION_SIZE:]

    def env_is_wrapped(self, wrapper_class: type, indices: object = None) -> list[bool]:  # noqa: ARG002
        return [False] * self.num_envs

    def get_attr(self, attr_name: str, indices: object = None) -> list[object]:  # noqa: ARG002
        return [getattr(self, attr_name)] * self.num_envs

    def set_attr(self, attr_name: str, value: object, indices: object = None) -> None:
        raise NotImplementedError

    def env_method(
        self,
        method_name: str,
        *args: object,
        **kwargs: object,
    ) -> list[object]:
        raise NotImplementedError
