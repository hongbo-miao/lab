from agent.episode import Episode


def looked_twice(episode: Episode) -> bool:
    """Return whether the model measured the cube again before its first grasp."""
    before_grasp = "\n".join(episode.answers).partition("robot.close()")[0]
    return before_grasp.count(f'("{episode.simulator.target}")') > 1
