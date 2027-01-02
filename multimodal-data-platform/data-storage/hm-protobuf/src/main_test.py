from pathlib import Path

import pytest
from main import (
    generate_motor_data,
    read_protobuf_messages,
    write_protobuf_message,
)


class TestMain:
    def test_reads_back_written_messages(self, tmp_path: Path) -> None:
        motor_data_path = tmp_path / "motor_data.pb"
        motors = generate_motor_data(3)

        for motor in motors:
            write_protobuf_message(motor_data_path, motor)
        df = read_protobuf_messages(motor_data_path)

        assert df["id"].to_list() == [motor.id for motor in motors]
        assert df["temperature5"].to_list() == [motor.temperature5 for motor in motors]

    @pytest.mark.parametrize("kept_byte_number", [2, 10])
    def test_raises_on_cut_off_message(
        self,
        tmp_path: Path,
        kept_byte_number: int,
    ) -> None:
        motor_data_path = tmp_path / "motor_data.pb"
        motor = generate_motor_data(1)[0]
        write_protobuf_message(motor_data_path, motor)
        complete_data = motor_data_path.read_bytes()
        motor_data_path.write_bytes(complete_data + complete_data[:kept_byte_number])

        with pytest.raises(EOFError, match="cut off"):
            read_protobuf_messages(motor_data_path)
