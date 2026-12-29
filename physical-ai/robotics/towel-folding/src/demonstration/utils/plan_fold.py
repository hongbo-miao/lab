import numpy as np
from demonstration.types.start_corner import StartCorner
from simulation.towel_simulation import HOME_COMMAND, MAX_FINGER_OPENING_M

HOVER_HEIGHT_M = 0.5
GRASP_HEIGHT_M = 0.413
RELEASE_HEIGHT_M = 0.421
ARC_HEIGHT_M = 0.1
GRASP_INSET_M = 0.025
RELEASE_INSET_M = 0.08
ARC_STEP_COUNT = 20


def plan_fold(
    towel_vertices: np.ndarray,
    start_corner: StartCorner,
    start_command: np.ndarray = HOME_COMMAND,
) -> np.ndarray:
    """Return the (step, 5) commands that fold one corner of a flat towel onto the opposite one."""
    # At a yaw of 0, the first vertex is the corner with the lowest y
    corners = [towel_vertices[0, 0, :2], towel_vertices[-1, -1, :2]]
    start, end = corners if start_corner == StartCorner.LEFT else reversed(corners)
    length_m = np.linalg.norm(end - start)
    direction = (end - start) / length_m
    diagonal = corners[1] - corners[0]
    yaw_rad = np.arctan2(-diagonal[0], diagonal[1])

    def get_command(distance_m: float, height_m: float, opening_m: float) -> np.ndarray:
        return np.array(
            [*(start + direction * distance_m), height_m, yaw_rad, opening_m],
        )

    opened, closed = MAX_FINGER_OPENING_M, 0.0
    release_distance_m = length_m - RELEASE_INSET_M
    commands = [start_command]

    def move(command: np.ndarray, step_count: int) -> None:
        commands.extend(np.linspace(commands[-1], command, step_count + 1)[1:])

    def hold(command: np.ndarray, step_count: int) -> None:
        commands.extend([command] * step_count)

    move(get_command(GRASP_INSET_M, HOVER_HEIGHT_M, opened), 10)
    move(get_command(GRASP_INSET_M, GRASP_HEIGHT_M, opened), 8)
    hold(get_command(GRASP_INSET_M, GRASP_HEIGHT_M, closed), 6)
    for angle_rad in np.linspace(0, np.pi, ARC_STEP_COUNT + 1)[1:]:
        progress = (1 - np.cos(angle_rad)) / 2
        distance_m = GRASP_INSET_M + (release_distance_m - GRASP_INSET_M) * progress
        height_m = RELEASE_HEIGHT_M + ARC_HEIGHT_M * np.sin(angle_rad)
        hold(get_command(distance_m, height_m, closed), 1)
    hold(get_command(release_distance_m, RELEASE_HEIGHT_M, opened), 6)
    move(get_command(release_distance_m, HOVER_HEIGHT_M, opened), 8)
    move(HOME_COMMAND, 6)
    return np.array(commands[1:])
