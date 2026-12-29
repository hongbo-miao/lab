"""Log messages in MCAP: ROS 2 rcl_interfaces/msg/Log, ROS 1 rosgraph_msgs/Log and foxglove.Log."""

from typing import Any

from recording_lance import LogLine

# Each format's level numbers, as in its message definition
ROS2_LEVELS = {10: "debug", 20: "info", 30: "warn", 40: "error", 50: "fatal"}
ROS1_LEVELS = {1: "debug", 2: "info", 4: "warn", 8: "error", 16: "fatal"}
FOXGLOVE_LEVELS = {1: "debug", 2: "info", 3: "warn", 4: "error", 5: "fatal"}
LEVEL_NAMES = {
    "debug": "debug",
    "info": "info",
    "warn": "warn",
    "warning": "warn",
    "error": "error",
    "fatal": "fatal",
}

LOG_SCHEMAS = {
    "rcl_interfaces/msg/Log": ("msg", ROS2_LEVELS),
    "rosgraph_msgs/Log": ("msg", ROS1_LEVELS),
    "foxglove.Log": ("message", FOXGLOVE_LEVELS),
}
# Fields that become columns, or that the timestamp already covers
COLUMN_FIELDS = frozenset(
    {"msg", "message", "level", "name", "header", "stamp", "timestamp"},
)


def _level(value: Any, levels: dict[int, str]) -> str | None:  # noqa: ANN401
    if isinstance(value, int):
        return levels.get(value)
    if isinstance(value, str):
        return LEVEL_NAMES.get(value.lower())
    return None


def is_log_schema(schema_name: str) -> bool:
    return schema_name in LOG_SCHEMAS


def to_log_line(
    schema_name: str,
    topic: str,
    timestamp_ns: int,
    message: dict[str, Any],
) -> LogLine:
    message_field, levels = LOG_SCHEMAS[schema_name]
    fields = {
        key: value
        for key, value in message.items()
        if key not in COLUMN_FIELDS and value not in (None, "", [])
    }
    return LogLine(
        timestamp_ns=timestamp_ns,
        source=topic,
        message=str(message.get(message_field, "")),
        level=_level(message.get("level"), levels),
        logger=message.get("name") or None,
        fields=fields or None,
    )
