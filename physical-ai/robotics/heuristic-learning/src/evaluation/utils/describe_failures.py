import numpy as np
from evaluation.types.episodes import (
    MAX_ANGLE_ERROR_RAD,
    MAX_POSITION_ERROR_M,
    Episodes,
)
from world.push_world import DECISIONS_PER_SECOND
from world.utils.measure_errors import measure_angle_errors, measure_position_errors


def describe_failures(episodes: Episodes, episode_count: int) -> str:
    """Write down what went wrong, for the agent that improves the program."""
    position_errors = measure_position_errors(episodes.boxes, episodes.targets)
    angle_errors = measure_angle_errors(episodes.boxes, episodes.targets)
    is_in_place = position_errors < MAX_POSITION_ERROR_M
    is_turned = angle_errors < MAX_ANGLE_ERROR_RAD
    is_failed = ~episodes.successes
    was_on_target = (is_in_place & is_turned).any(axis=0)
    last_moves = np.ptp(episodes.fingers[-3 * DECISIONS_PER_SECOND :], axis=0)
    lines = [
        f"{is_failed.sum()} of {len(is_failed)} episodes failed. At the end of these:",
        f"- wrong place, right angle: {(is_failed & ~is_in_place[-1] & is_turned[-1]).sum()}",
        f"- right place, wrong angle: {(is_failed & is_in_place[-1] & ~is_turned[-1]).sum()}",
        f"- both wrong: {(is_failed & ~is_in_place[-1] & ~is_turned[-1]).sum()}",
        f"- finger stood still: {(is_failed & (last_moves.max(axis=1) < 0.03)).sum()}",
        f"- was on the target before: {(is_failed & was_on_target).sum()}",
    ]
    for episode in np.flatnonzero(is_failed)[:episode_count]:
        x, y, angle = episodes.targets[episode]
        lines.append(f"Episode {episode}, target ({x:.2f}, {y:.2f}), {angle:.2f} rad")
        for step in range(0, len(episodes.boxes), DECISIONS_PER_SECOND):
            finger_x, finger_y = episodes.fingers[step, episode]
            box_x, box_y, box_angle = episodes.boxes[step, episode]
            lines.append(
                f"  {step / DECISIONS_PER_SECOND:.0f} s: "
                f"finger ({finger_x:.2f}, {finger_y:.2f}), "
                f"box ({box_x:.2f}, {box_y:.2f}), {box_angle:.2f} rad, "
                f"off by {100 * position_errors[step, episode]:.1f} cm "
                f"and {np.degrees(angle_errors[step, episode]):.0f} degrees",
            )
    return "\n".join(lines)
