import json
from pathlib import Path

import numpy as np
import pytest
from conversion.utils.mcap_converter import McapConverter, _align_to_names
from conversion.utils.point_clouds import to_point_cloud
from generation.utils.generate_mcap_sample import (
    JOINT_NAMES,
    START_NS,
    write_sample_mcap,
)
from recording_lance import (
    RecordingLanceWriter,
    open_table,
    read_table,
    validate_tables,
)


@pytest.fixture
def tables_dir(tmp_path: Path) -> Path:
    input_path = tmp_path / "sample.mcap"
    # 2 Hz, so 30 frames span 15 s and fill more than one 10 s clip
    write_sample_mcap(input_path, frame_count=30, frame_rate_hz=2)
    output_dir = tmp_path / "recording-lance"
    with RecordingLanceWriter(output_dir) as writer:
        session_id = McapConverter(writer).convert(input_path, origin="simulation")
    assert session_id == "sample"
    validate_tables(output_dir)
    return output_dir


def test_session_and_episode(tables_dir: Path) -> None:
    sessions = read_table(tables_dir, "sessions").to_pylist()
    assert len(sessions) == 1
    assert sessions[0]["source_format"] == "mcap"
    assert sessions[0]["origin"] == "simulation"
    assert sessions[0]["start_timestamp_ns"] == START_NS
    episodes = read_table(tables_dir, "episodes").to_pylist()
    assert [episode["episode_id"] for episode in episodes] == ["sample/000000"]


def test_joint_states_become_named_signals(tables_dir: Path) -> None:
    signals = {
        row["signal"]: row for row in read_table(tables_dir, "signals").to_pylist()
    }
    assert signals["/joint_states/position"]["value_names"] == JOINT_NAMES
    assert (
        signals["/joint_states/position"]["source_message_type"]
        == "sensor_msgs/msg/JointState"
    )
    assert "/odom/pose/x" in signals
    # Empty arrays and headers carry no measurements
    assert "/joint_states/effort" not in signals
    assert not any("header" in signal for signal in signals)

    timeseries = read_table(tables_dir, "timeseries").to_pylist()
    positions = [row for row in timeseries if row["signal"] == "/joint_states/position"]
    assert len(positions) == 30
    assert positions[2]["values"] == pytest.approx([0.2, 0.4, 0.6])
    assert positions[2]["timestamp_ns"] == START_NS + 2 * 500_000_000


def test_rosout_becomes_log_lines(tables_dir: Path) -> None:
    logs = read_table(tables_dir, "logs").to_pylist()
    assert [row["message"] for row in logs] == ["step 0", "step 10", "step 20"]
    assert [row["level"] for row in logs] == ["info", "warn", "warn"]
    assert logs[0]["logger"] == "arm_controller"
    assert logs[0]["source"] == "/rosout"
    assert json.loads(logs[0]["fields_json"]) == {
        "file": "controller.cpp",
        "function": "update",
        "line": 42,
    }
    signals = {row["signal"] for row in read_table(tables_dir, "signals").to_pylist()}
    assert not any(signal.startswith("/rosout") for signal in signals)


def test_lidar_becomes_point_clouds(tables_dir: Path) -> None:
    clouds = read_table(tables_dir, "point_clouds").to_pylist()
    assert len(clouds) == 6
    cloud = clouds[1]
    assert cloud["source"] == "/lidar/points"
    assert cloud["frame_id"] == "lidar"
    assert cloud["point_count"] == 100
    assert cloud["point_step"] == 16
    assert [field["name"] for field in json.loads(cloud["point_fields_json"])] == [
        "x",
        "y",
        "z",
        "intensity",
    ]
    blob = open_table(tables_dir, "point_clouds").take_blobs("points", indices=[1])[0]
    with blob:
        points = np.frombuffer(blob.read(), dtype="<f4").reshape(-1, 4)
    assert points[0].tolist() == pytest.approx([1.0, 0.0, 0.5, 0.0])
    signals = {row["signal"] for row in read_table(tables_dir, "signals").to_pylist()}
    assert not any(signal.startswith("/lidar") for signal in signals)


def test_big_endian_points_are_stored_little_endian() -> None:
    values = np.array([[1.5, -2.0]], dtype=">f4")
    cloud = to_point_cloud(
        "sensor_msgs/msg/PointCloud2",
        "/lidar",
        0,
        {
            "height": 1,
            "width": 1,
            "fields": [
                {"name": "x", "offset": 0, "datatype": 7, "count": 1},
                {"name": "y", "offset": 4, "datatype": 7, "count": 1},
            ],
            "is_bigendian": True,
            "point_step": 8,
            "row_step": 8,
            "data": values.tobytes(),
        },
    )
    assert cloud is not None
    assert np.frombuffer(cloud.points, dtype="<f4").tolist() == [1.5, -2.0]


def test_camera_becomes_video_segments(tables_dir: Path) -> None:
    segments = read_table(
        tables_dir,
        "video_segments",
        columns=["camera", "frame_count", "width_px", "height_px"],
    ).to_pylist()
    assert {segment["camera"] for segment in segments} == {"/camera/front/compressed"}
    assert [segment["frame_count"] for segment in segments] == [20, 10]
    assert (segments[0]["width_px"], segments[0]["height_px"]) == (64, 48)
    frame_index = read_table(tables_dir, "video_frames").to_pylist()
    assert [row["timestamp_ns"] for row in frame_index] == [
        START_NS + i * 500_000_000 for i in range(30)
    ]


def test_converting_twice_skips_existing_session(tmp_path: Path) -> None:
    input_path = tmp_path / "sample.mcap"
    write_sample_mcap(input_path, frame_count=3)
    output_dir = tmp_path / "recording-lance"
    with RecordingLanceWriter(output_dir) as writer:
        assert McapConverter(writer).convert(input_path) == "sample"
    with RecordingLanceWriter(output_dir) as writer:
        assert McapConverter(writer).convert(input_path) is None
    assert read_table(output_dir, "sessions").num_rows == 1


def test_reordered_names_are_aligned() -> None:
    first_names = ["shoulder", "elbow"]
    assert _align_to_names("s", [2.0, 1.0], ["elbow", "shoulder"], first_names) == [
        1.0,
        2.0,
    ]
    assert _align_to_names("s", [1.0, 2.0], ["wrist", "elbow"], first_names) is None
