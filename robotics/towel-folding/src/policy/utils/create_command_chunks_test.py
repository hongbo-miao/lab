import numpy as np
from policy.utils.create_command_chunks import create_command_chunks


class TestCreateCommandChunks:
    def test_repeats_the_last_command(self) -> None:
        commands = np.array([[1.0], [2.0], [3.0]])

        chunks = create_command_chunks(commands, chunk_length=2)

        assert chunks[..., 0].tolist() == [[1, 2], [2, 3], [3, 3]]
