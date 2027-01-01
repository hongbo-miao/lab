from pathlib import Path

import matplotlib.pyplot as plt
from evaluation.types.scene import Scene
from evaluation.utils.method_colors import METHOD_COLORS
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import Rectangle

FRAMES_PER_SECOND = 25
CART_WIDTH = 0.8
CART_HEIGHT = 0.4
POLE_LENGTH = 1.0
TRACK_LENGTH = 2.4


def save_video(scenes: list[Scene], output_path: Path) -> None:
    """Show the methods side by side, one scene after the other."""
    methods = list(scenes[0].states_by_method)
    figure, axes = plt.subplots(1, len(methods), figsize=(10, 3.6))
    figure.subplots_adjust(left=0.02, right=0.98, bottom=0.02, top=0.8, wspace=0.05)
    title = figure.suptitle("", fontsize=14, y=0.97)
    carts, poles, warnings = [], [], []
    for axis, method in zip(axes, methods, strict=True):
        axis.set(
            xlim=(-TRACK_LENGTH, TRACK_LENGTH),
            ylim=(-1.5, 1.5),
            xticks=[],
            yticks=[],
        )
        axis.set_aspect("equal")
        axis.set_title(method, color=METHOD_COLORS[method], fontsize=12)
        axis.axhline(0, color="#c3c2b7", zorder=0)
        cart = Rectangle((0, 0), CART_WIDTH, CART_HEIGHT, color="#52514e")
        carts.append(axis.add_patch(cart))
        poles.append(
            axis.plot(
                [],
                [],
                color=METHOD_COLORS[method],
                linewidth=6,
                solid_capstyle="round",
            )[0],
        )
        warnings.append(axis.text(0, 0.6, "Off the track", ha="center"))
    frames = [
        (scene, step)
        for scene in scenes
        for step in range(len(scene.states_by_method[methods[0]]))
    ]

    def draw(frame: tuple[Scene, int]) -> list:
        scene, step = frame
        title.set_text(scene.title)
        for method, cart, pole, warning in zip(
            methods,
            carts,
            poles,
            warnings,
            strict=True,
        ):
            position, _, angle, _ = scene.states_by_method[method][step]
            cart.set_xy((position - CART_WIDTH / 2, -CART_HEIGHT / 2))
            pole.set_data(
                [position, position + POLE_LENGTH * angle.sin()],
                [0, POLE_LENGTH * angle.cos()],
            )
            warning.set_visible(bool(position.abs() > TRACK_LENGTH))
        return [title, *carts, *poles, *warnings]

    animation = FuncAnimation(figure, draw, frames=frames)
    animation.save(output_path, writer=PillowWriter(fps=FRAMES_PER_SECOND), dpi=80)
    plt.close(figure)
