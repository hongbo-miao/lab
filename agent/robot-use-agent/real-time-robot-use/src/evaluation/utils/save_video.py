from pathlib import Path

import mujoco
import numpy as np
from agent.episode import Episode
from agent.play import play
from evaluation.types.experiment import Experiment
from PIL import Image
from robot.types.scene import Scene
from transformers import PreTrainedModel, PreTrainedTokenizerBase

FRAME_SIZE = (480, 360)
STEPS_PER_FRAME = 2
LAST_FRAME_SECONDS = 2


def save_video(
    model: PreTrainedModel,
    tokenizer: PreTrainedTokenizerBase,
    experiment: Experiment,
    scene: Scene,
    path: Path,
) -> Episode:
    """Film the robot while the model does one task."""
    episode = Episode(tokenizer, scene, experiment.style, seed=0)
    simulator = episode.simulator
    frames: list[Image.Image] = []
    with mujoco.Renderer(simulator.model, FRAME_SIZE[1], FRAME_SIZE[0]) as renderer:

        def film() -> None:
            if simulator.steps % STEPS_PER_FRAME == 0 or simulator.over:
                renderer.update_scene(simulator.data, camera="front")
                frames.append(Image.fromarray(np.array(renderer.render())))

        film()
        simulator.on_step = film
        play(model, tokenizer, [episode], experiment.options)
    frames += [frames[-1]] * (10 * LAST_FRAME_SECONDS)
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=100, loop=0)
    return episode
