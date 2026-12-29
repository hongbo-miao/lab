import numpy as np


def create_command_chunks(commands: np.ndarray, chunk_length: int) -> np.ndarray:
    """Return for each step the commands from there on. The last command is repeated at the end."""
    step_indexes = np.arange(len(commands))[:, None] + np.arange(chunk_length)
    return commands[np.minimum(step_indexes, len(commands) - 1)]
