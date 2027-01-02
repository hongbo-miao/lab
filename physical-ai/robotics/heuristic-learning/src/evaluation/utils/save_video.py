from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from evaluation.types.scene import Scene
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import Rectangle
from world.push_world import DECISIONS_PER_SECOND, EPISODE_STEP_COUNT
from world.types.conditions import Conditions
from world.utils.create_model import UPPER_ARM_LENGTH_M

SPEED_UP = 2
SUCCESS_COLOR = "#1baf7a"


def save_video(scenes: list[Scene], output_path: Path) -> None:
    """Show the table from above, one panel for each method."""
    panel_count = len(scenes[0].episodes_by_name)
    figure, axes = plt.subplots(1, panel_count, figsize=(3.4 * panel_count, 4.2))
    figure.subplots_adjust(left=0.01, right=0.99, bottom=0.02, top=0.82, wspace=0.03)
    title = figure.suptitle("", fontsize=14, y=0.97)
    frames = [
        (scene, step)
        for scene in scenes
        for step in range(0, EPISODE_STEP_COUNT, SPEED_UP)
    ]
    size = (Conditions().box_length_m, Conditions().box_width_m)

    def draw(frame: tuple[Scene, int]) -> list:
        scene, step = frame
        title.set_text(scene.title)
        for axis, (name, episodes) in zip(
            axes,
            scene.episodes_by_name.items(),
            strict=True,
        ):
            axis.clear()
            axis.set(xlim=(-0.12, 0.6), ylim=(-0.42, 0.42), xticks=[], yticks=[])
            axis.set_aspect("equal")
            axis.set_title(name, fontsize=11)
            for place, style in (
                (
                    episodes.targets[scene.episode],
                    {"fill": False, "edgecolor": SUCCESS_COLOR, "linewidth": 2},
                ),
                (episodes.boxes[step, scene.episode], {"color": "#2a78d6"}),
            ):
                x, y, angle_rad = place
                axis.add_patch(
                    Rectangle(
                        (x - size[0] / 2, y - size[1] / 2),
                        *size,
                        angle=np.degrees(angle_rad),
                        rotation_point="center",
                        **style,
                    ),
                )
            shoulder_rad = episodes.joints[step, scene.episode, 0]
            finger_x, finger_y = episodes.fingers[step, scene.episode]
            axis.plot(
                [0, UPPER_ARM_LENGTH_M * np.cos(shoulder_rad), finger_x],
                [0, UPPER_ARM_LENGTH_M * np.sin(shoulder_rad), finger_y],
                color="#52514e",
                alpha=0.5,
                linewidth=6,
                solid_capstyle="round",
                solid_joinstyle="round",
            )
            axis.plot(finger_x, finger_y, "o", color="#eb6834", markersize=8)
            if step >= EPISODE_STEP_COUNT - DECISIONS_PER_SECOND:
                is_success = episodes.successes[scene.episode]
                axis.text(
                    0.24,
                    -0.39,
                    "On the target" if is_success else "Missed",
                    ha="center",
                    color=SUCCESS_COLOR if is_success else "#c0392b",
                    fontsize=12,
                )
        return []

    animation = FuncAnimation(figure, draw, frames=frames)
    animation.save(output_path, writer=PillowWriter(fps=DECISIONS_PER_SECOND), dpi=80)
    plt.close(figure)
