import struct
from pathlib import Path

import duckdb
import pytest
from main import query_motors, read_messages

PROTO_PATH = Path(__file__).parent / "protos/production.iot.motor.proto"


def encode_motor(motor_id: str, timestamp_ns: int, temperature: float) -> bytes:
    message = b"\x0a" + bytes([len(motor_id)]) + motor_id.encode()
    message += b"\x10" + bytes([timestamp_ns])
    for field_number in range(3, 8):
        message += bytes([field_number << 3 | 1]) + struct.pack("<d", temperature)
    return message


class TestReadMessages:
    def test_splits_messages(self, tmp_path: Path) -> None:
        motor_data_path = tmp_path / "motor_data.pb"
        motor_data_path.write_bytes(b"\x02\x00\x00\x00ab\x01\x00\x00\x00c")

        assert read_messages(motor_data_path) == [b"ab", b"c"]

    @pytest.mark.parametrize("data", [b"\x02\x00", b"\x02\x00\x00\x00a"])
    def test_raises_on_cut_off_message(self, tmp_path: Path, data: bytes) -> None:
        motor_data_path = tmp_path / "motor_data.pb"
        motor_data_path.write_bytes(data)

        with pytest.raises(EOFError, match="cut off"):
            read_messages(motor_data_path)


class TestQueryMotors:
    def test_decodes_messages_in_time_order(self) -> None:
        messages = [
            encode_motor("motor002", 2, 20.5),
            encode_motor("motor001", 1, 10.5),
        ]

        with duckdb.connect() as conn:
            conn.install_extension("protoduck", repository="community")
            conn.load_extension("protoduck")
            df = query_motors(conn, PROTO_PATH, messages)

        assert df["id"].to_list() == ["motor001", "motor002"]
        assert df["timestamp_ns"].to_list() == [1, 2]
        assert df["temperature1"].to_list() == [10.5, 20.5]
        assert df["temperature5"].to_list() == [10.5, 20.5]
