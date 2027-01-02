from agent.episode import Episode


def looked_twice(episode: Episode) -> bool:
    """Return whether the model measured the first cube again before its first grasp."""
    return episode.robot.measured_before_grasp.count(episode.scene.goals[0].cube) > 1
