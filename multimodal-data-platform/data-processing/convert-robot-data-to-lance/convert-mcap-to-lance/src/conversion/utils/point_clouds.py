"""Point clouds in MCAP: ROS sensor_msgs/PointCloud2 and foxglove.PointCloud."""

from typing import Any

import numpy as np
from conversion.utils.message_flattening import as_bytes
from recording_lance import PointCloud, PointField

# Each format's field type numbers, as in its message definition
ROS_FIELD_TYPES = {
    1: "int8",
    2: "uint8",
    3: "int16",
    4: "uint16",
    5: "int32",
    6: "uint32",
    7: "float32",
    8: "float64",
}
FOXGLOVE_FIELD_TYPES = {
    1: "uint8",
    2: "int8",
    3: "uint16",
    4: "int16",
    5: "uint32",
    6: "int32",
    7: "float32",
    8: "float64",
}
ROS_SCHEMAS = frozenset({"sensor_msgs/msg/PointCloud2", "sensor_msgs/PointCloud2"})
FOXGLOVE_SCHEMA = "foxglove.PointCloud"
TYPE_SIZES = {
    "int8": 1,
    "uint8": 1,
    "int16": 2,
    "uint16": 2,
    "int32": 4,
    "uint32": 4,
    "float32": 4,
    "float64": 8,
}


def is_point_cloud_schema(schema_name: str) -> bool:
    return schema_name in ROS_SCHEMAS or schema_name == FOXGLOVE_SCHEMA


def _to_little_endian(
    points: np.ndarray,
    fields: list[PointField],
) -> np.ndarray:
    """Byte-swap each field of big-endian points in place."""
    for point_field in fields:
        size = TYPE_SIZES[point_field.type]
        if size == 1:
            continue
        end = point_field.offset + size * point_field.count
        values = points[:, point_field.offset : end].reshape(
            -1,
            point_field.count,
            size,
        )
        points[:, point_field.offset : end] = values[:, :, ::-1].reshape(
            len(points),
            -1,
        )
    return points


def _ros_point_cloud(
    topic: str,
    timestamp_ns: int,
    message: dict[str, Any],
) -> PointCloud | None:
    data = as_bytes(message.get("data"))
    point_step = message.get("point_step")
    if data is None or not point_step:
        return None
    fields = [
        PointField(
            name=field["name"],
            offset=field["offset"],
            type=ROS_FIELD_TYPES[field["datatype"]],
            count=field.get("count") or 1,
        )
        for field in message.get("fields", [])
    ]
    width, height = message.get("width", 0), message.get("height", 0)
    row_step = message.get("row_step") or width * point_step
    # Rows may be padded to row_step; keep only the points
    rows = np.frombuffer(data, dtype=np.uint8)[: height * row_step].reshape(
        height,
        row_step,
    )
    points = rows[:, : width * point_step].reshape(-1, point_step)
    if message.get("is_bigendian"):
        points = _to_little_endian(points.copy(), fields)
    return PointCloud(
        timestamp_ns=timestamp_ns,
        source=topic,
        point_step=point_step,
        fields=fields,
        points=points.tobytes(),
        frame_id=(message.get("header") or {}).get("frame_id") or None,
    )


def _foxglove_point_cloud(
    topic: str,
    timestamp_ns: int,
    message: dict[str, Any],
) -> PointCloud | None:
    data = as_bytes(message.get("data"))
    point_step = message.get("point_stride")
    if data is None or not point_step:
        return None
    fields = [
        PointField(
            name=field["name"],
            offset=field["offset"],
            type=FOXGLOVE_FIELD_TYPES[field["type"]],
        )
        for field in message.get("fields", [])
    ]
    return PointCloud(
        timestamp_ns=timestamp_ns,
        source=topic,
        point_step=point_step,
        fields=fields,
        points=data[: len(data) - len(data) % point_step],
        frame_id=message.get("frame_id") or None,
    )


def to_point_cloud(
    schema_name: str,
    topic: str,
    timestamp_ns: int,
    message: dict[str, Any],
) -> PointCloud | None:
    """Return the message's points, or None when it has none."""
    if schema_name == FOXGLOVE_SCHEMA:
        return _foxglove_point_cloud(topic, timestamp_ns, message)
    return _ros_point_cloud(topic, timestamp_ns, message)
