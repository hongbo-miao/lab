"""
Recording data layout in Lance.

The tables are defined once, in Rust (rust/core/src/schema.rs), and this module takes them from
the extension, so the Python writer and the Rust readers cannot disagree. See that file for the
conventions every converter follows.
"""

from typing import Final

import lance  # noqa: F401  # Registers the lance.blob.v2 extension type the clip column uses
import pyarrow as pa

from recording_lance import _core

SCHEMA_VERSION: Final[str] = _core.SCHEMA_VERSION

SESSIONS_TABLE: Final[str] = _core.SESSIONS_TABLE
EPISODES_TABLE: Final[str] = _core.EPISODES_TABLE
SIGNALS_TABLE: Final[str] = _core.SIGNALS_TABLE
TIMESERIES_TABLE: Final[str] = _core.TIMESERIES_TABLE
VIDEO_SEGMENTS_TABLE: Final[str] = _core.VIDEO_SEGMENTS_TABLE
VIDEO_FRAMES_TABLE: Final[str] = _core.VIDEO_FRAMES_TABLE
LOGS_TABLE: Final[str] = _core.LOGS_TABLE
POINT_CLOUDS_TABLE: Final[str] = _core.POINT_CLOUDS_TABLE
BLOB_COLUMNS: Final = frozenset(_core.BLOB_COLUMNS)

SOURCE_FORMATS: Final = frozenset(_core.SOURCE_FORMATS)
ORIGINS: Final = frozenset(_core.ORIGINS)
TIME_REFERENCES: Final = frozenset(_core.TIME_REFERENCES)
SIGNAL_ROLES: Final = frozenset(_core.SIGNAL_ROLES)
LOG_LEVELS: Final = frozenset(_core.LOG_LEVELS)
POINT_FIELD_TYPES: Final = frozenset(_core.POINT_FIELD_TYPES)

TABLE_SCHEMAS: Final[dict[str, pa.Schema]] = _core.table_schemas()
SESSIONS_SCHEMA: Final = TABLE_SCHEMAS[SESSIONS_TABLE]
EPISODES_SCHEMA: Final = TABLE_SCHEMAS[EPISODES_TABLE]
SIGNALS_SCHEMA: Final = TABLE_SCHEMAS[SIGNALS_TABLE]
TIMESERIES_SCHEMA: Final = TABLE_SCHEMAS[TIMESERIES_TABLE]
VIDEO_SEGMENTS_SCHEMA: Final = TABLE_SCHEMAS[VIDEO_SEGMENTS_TABLE]
VIDEO_FRAMES_SCHEMA: Final = TABLE_SCHEMAS[VIDEO_FRAMES_TABLE]
LOGS_SCHEMA: Final = TABLE_SCHEMAS[LOGS_TABLE]
POINT_CLOUDS_SCHEMA: Final = TABLE_SCHEMAS[POINT_CLOUDS_TABLE]


def make_episode_id(session_id: str, episode_index: int) -> str:
    return f"{session_id}/{episode_index:06d}"
