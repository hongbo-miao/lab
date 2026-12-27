from pathlib import Path

import imageio_ffmpeg
from evaluation.utils.evaluate_policy import evaluate_policy
from policy.networks.push_policy import PushPolicy
from rendering.world_renderer import WorldRenderer
from task.push_task import PushTask
from world.constants.scene import COMMANDS_PER_SECOND

VIDEO_SIZE = (960, 720)


def record_pushes(policy: PushPolicy, task: PushTask, path: Path) -> None:
    """Film one push on every table, and show them one after another."""
    renderer = WorldRenderer(*VIDEO_SIZE)
    videos = [[] for _ in range(task.world.count)]

    def film() -> None:
        for index, frames in enumerate(videos):
            frames.append(
                renderer.render(task.world, index, "front", task.targets[index]),
            )

    evaluate_policy(policy, task, on_step=film)
    renderer.close()
    writer = imageio_ffmpeg.write_frames(str(path), VIDEO_SIZE, fps=COMMANDS_PER_SECOND)
    writer.send(None)
    for frames in videos:
        for frame in frames:
            writer.send(frame.tobytes())
    writer.close()
