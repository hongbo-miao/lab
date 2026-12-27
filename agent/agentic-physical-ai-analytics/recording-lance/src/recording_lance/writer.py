import json
import logging
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import TracebackType
from typing import Any, Self

import lance
import numpy as np
import pyarrow as pa
import pyarrow.compute as pc

from recording_lance._core import build_timeseries_batch
from recording_lance.reader import open_existing_table, table_uri
from recording_lance.schemas import (
    BLOB_COLUMNS,
    EPISODES_TABLE,
    LOG_LEVELS,
    LOGS_TABLE,
    ORIGINS,
    POINT_CLOUDS_TABLE,
    POINT_FIELD_TYPES,
    SCHEMA_VERSION,
    SESSIONS_TABLE,
    SIGNAL_ROLES,
    SIGNALS_TABLE,
    SOURCE_FORMATS,
    TABLE_SCHEMAS,
    TIMESERIES_TABLE,
    VIDEO_FRAMES_TABLE,
    VIDEO_SEGMENTS_TABLE,
)
from recording_lance.video import (
    EncodedSegment,
    SegmentedVideoEncoder,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Session:
    session_id: str
    source_format: str
    source_uri: str
    origin: str | None = None
    platform_id: str | None = None
    platform_type: str | None = None
    frame_rate_hz: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.source_format not in SOURCE_FORMATS:
            msg = f"source_format must be one of {sorted(SOURCE_FORMATS)}, got {self.source_format!r}"
            raise ValueError(msg)
        if self.origin is not None and self.origin not in ORIGINS:
            msg = f"origin must be one of {sorted(ORIGINS)}, got {self.origin!r}"
            raise ValueError(msg)


@dataclass(frozen=True)
class Episode:
    episode_id: str
    session_id: str
    episode_index: int
    task: str | None = None
    split: str | None = None
    duration_ns: int | None = None
    frame_count: int | None = None


@dataclass(frozen=True)
class Signal:
    session_id: str
    signal: str
    source_message_type: str | None = None
    value_names: list[str] | None = None
    role: str | None = None
    unit: str | None = None

    def __post_init__(self) -> None:
        if self.role is not None and self.role not in SIGNAL_ROLES:
            msg = f"role must be one of {sorted(SIGNAL_ROLES)}, got {self.role!r}"
            raise ValueError(msg)


@dataclass(frozen=True)
class LogLine:
    """One log line the robot recorded."""

    relative_time_ns: int
    source: str
    message: str
    level: str | None = None
    logger: str | None = None
    fields: dict[str, Any] | None = None

    def __post_init__(self) -> None:
        if self.level is not None and self.level not in LOG_LEVELS:
            msg = f"level must be one of {sorted(LOG_LEVELS)}, got {self.level!r}"
            raise ValueError(msg)


@dataclass(frozen=True)
class PointField:
    name: str
    offset: int
    type: str
    count: int = 1

    def __post_init__(self) -> None:
        if self.type not in POINT_FIELD_TYPES:
            msg = f"type must be one of {sorted(POINT_FIELD_TYPES)}, got {self.type!r}"
            raise ValueError(msg)


@dataclass(frozen=True)
class PointCloud:
    """One point cloud: point_count points of point_step bytes each, little-endian, unpadded."""

    relative_time_ns: int
    source: str
    point_step: int
    fields: list[PointField]
    points: bytes
    frame_id: str | None = None

    @property
    def point_count(self) -> int:
        return len(self.points) // self.point_step

    def __post_init__(self) -> None:
        if self.point_step <= 0 or len(self.points) % self.point_step:
            msg = f"points must be whole points of {self.point_step} bytes, got {len(self.points)} bytes"
            raise ValueError(msg)


class VideoWriter:
    """Encode one camera of one episode and hand finished clips to the RecordingLanceWriter."""

    def __init__(
        self,
        writer: "RecordingLanceWriter",
        session_id: str,
        episode_id: str,
        camera: str,
    ) -> None:
        self._writer = writer
        self._session_id = session_id
        self._episode_id = episode_id
        self._camera = camera
        self._encoder = SegmentedVideoEncoder(writer.video_threads)
        self._segment_index = 0
        self._frame_index = 0

    def add_frame(self, relative_time_ns: int, image: np.ndarray) -> None:
        segment = self._encoder.add_frame(relative_time_ns, image)
        if segment is not None:
            self._write(segment)

    def close(self) -> None:
        segment = self._encoder.finish()
        if segment is not None:
            self._write(segment)

    def _write(self, segment: EncodedSegment) -> None:
        segment_id = f"{self._episode_id}/{self._camera}/{self._segment_index:06d}"
        self._writer.append_video_segment(
            segment_id=segment_id,
            session_id=self._session_id,
            episode_id=self._episode_id,
            camera=self._camera,
            segment_index=self._segment_index,
            first_frame_index=self._frame_index,
            segment=segment,
        )
        self._segment_index += 1
        self._frame_index += len(segment.frames)

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if exc_type is None:
            self.close()


class RecordingLanceWriter:
    """
    Append rows to the recording Lance tables under one directory.

    Rows are buffered and appended in batches. Each table is a separate Lance dataset at
    `{output_dir}/{table}.lance`; output_dir is a local folder or an object store URI such as
    s3://bucket/recording, with storage_options for its credentials.
    """

    def __init__(
        self,
        output_dir: Path | str,
        max_buffered_rows: int = 200_000,
        max_buffered_video_bytes: int = 256 * 1024 * 1024,
        storage_options: dict[str, str] | None = None,
        video_threads: int | None = None,
    ) -> None:
        self.output_dir = str(output_dir).rstrip("/")
        # Encoder threads per video; None uses every core
        self.video_threads = video_threads
        self._storage_options = storage_options
        self._max_buffered_rows = max_buffered_rows
        self._max_buffered_video_bytes = max_buffered_video_bytes
        self._buffers: dict[str, list[pa.RecordBatch]] = {
            name: [] for name in TABLE_SCHEMAS
        }
        self._buffered_rows: dict[str, int] = dict.fromkeys(TABLE_SCHEMAS, 0)
        self._buffered_video_bytes = 0
        self._written_signals: set[tuple[str, str]] = set()

    def table_uri(self, table: str) -> str:
        return table_uri(self.output_dir, table)

    def has_session(self, session_id: str) -> bool:
        dataset = self._open(SESSIONS_TABLE)
        if dataset is None:
            return False
        matches = dataset.to_table(
            columns=["_session_id"],
            filter=pc.field("_session_id") == session_id,
        )
        return matches.num_rows > 0

    def remove_incomplete_session(self, session_id: str) -> None:
        """Delete rows an interrupted conversion already saved, since its session row was never written."""
        escaped = session_id.replace("'", "''")
        for table in TABLE_SCHEMAS:
            dataset = None if table == SESSIONS_TABLE else self._open(table)
            if dataset is not None:
                dataset.delete(f"_session_id = '{escaped}'")

    def write_session(self, session: Session) -> None:
        row = {
            "_session_id": session.session_id,
            "_source_format": session.source_format,
            "_source_uri": session.source_uri,
            "_origin": session.origin,
            "platform_id": session.platform_id,
            "platform_type": session.platform_type,
            "frame_rate_hz": session.frame_rate_hz,
            "_schema_version": SCHEMA_VERSION,
            "_metadata_json": json.dumps(session.metadata, sort_keys=True, default=str),
        }
        self._append_rows(SESSIONS_TABLE, [row])

    def write_episode(self, episode: Episode) -> None:
        self._append_rows(
            EPISODES_TABLE,
            [
                {
                    "_episode_id": episode.episode_id,
                    "_session_id": episode.session_id,
                    "episode_index": episode.episode_index,
                    "task": episode.task,
                    "split": episode.split,
                    "_duration_ns": episode.duration_ns,
                    "frame_count": episode.frame_count,
                },
            ],
        )

    def write_signal(self, signal: Signal) -> None:
        key = (signal.session_id, signal.signal)
        if key in self._written_signals:
            return
        self._written_signals.add(key)
        self._append_rows(
            SIGNALS_TABLE,
            [
                {
                    "_session_id": signal.session_id,
                    "signal": signal.signal,
                    "source_message_type": signal.source_message_type,
                    "value_names": signal.value_names,
                    "_role": signal.role,
                    "unit": signal.unit,
                },
            ],
        )

    def write_timeseries(
        self,
        session_id: str,
        episode_id: str,
        signal: str,
        relative_time_ns: Sequence[int] | np.ndarray,
        values: Sequence[Sequence[float]] | np.ndarray,
    ) -> None:
        """Write one signal. `values` has one row per time; rows may differ in length."""
        times = np.asarray(relative_time_ns, dtype=np.int64)
        if len(times) == 0:
            return
        batch = build_timeseries_batch(
            session_id,
            episode_id,
            signal,
            times,
            _values_for_rust(values),
        )
        self._append_batch(TIMESERIES_TABLE, batch)

    def write_logs(
        self,
        session_id: str,
        episode_id: str,
        lines: Sequence[LogLine],
    ) -> None:
        self._append_rows(
            LOGS_TABLE,
            [
                {
                    "_session_id": session_id,
                    "_episode_id": episode_id,
                    "_relative_time_ns": line.relative_time_ns,
                    "source": line.source,
                    "level": line.level,
                    "logger": line.logger,
                    "message": line.message,
                    "fields_json": json.dumps(line.fields, default=str)
                    if line.fields
                    else None,
                }
                for line in lines
            ],
        )

    def write_point_clouds(
        self,
        session_id: str,
        episode_id: str,
        clouds: Sequence[PointCloud],
    ) -> None:
        self._append_rows(
            POINT_CLOUDS_TABLE,
            [
                {
                    "_session_id": session_id,
                    "_episode_id": episode_id,
                    "_relative_time_ns": cloud.relative_time_ns,
                    "source": cloud.source,
                    "frame_id": cloud.frame_id,
                    "point_count": cloud.point_count,
                    "point_step": cloud.point_step,
                    "point_fields_json": json.dumps(
                        [vars(point_field) for point_field in cloud.fields],
                    ),
                    "points": cloud.points,
                }
                for cloud in clouds
            ],
        )

    def open_video(self, session_id: str, episode_id: str, camera: str) -> VideoWriter:
        return VideoWriter(self, session_id, episode_id, camera)

    def append_video_segment(
        self,
        segment_id: str,
        session_id: str,
        episode_id: str,
        camera: str,
        segment_index: int,
        first_frame_index: int,
        segment: EncodedSegment,
    ) -> None:
        self._append_rows(
            VIDEO_SEGMENTS_TABLE,
            [
                {
                    "_segment_id": segment_id,
                    "_session_id": session_id,
                    "_episode_id": episode_id,
                    "camera": camera,
                    "_segment_index": segment_index,
                    "_relative_time_ns": segment.relative_time_ns,
                    "_duration_ns": segment.duration_ns,
                    "_frame_count": len(segment.frames),
                    "_codec": segment.codec,
                    "width_px": segment.width_px,
                    "height_px": segment.height_px,
                    "_clip": segment.clip,
                },
            ],
        )
        self._append_batch(
            VIDEO_FRAMES_TABLE,
            segment.frames.to_video_frames_batch(
                session_id,
                episode_id,
                camera,
                segment_id,
                first_frame_index,
            ),
        )
        self._buffered_video_bytes += len(segment.clip)
        if self._buffered_video_bytes >= self._max_buffered_video_bytes:
            self._flush_table(VIDEO_SEGMENTS_TABLE)
            self._flush_table(VIDEO_FRAMES_TABLE)

    def flush(self) -> None:
        # Sessions go last so a session row only exists once all its data is written
        tables = [table for table in TABLE_SCHEMAS if table != SESSIONS_TABLE]
        for table in [*tables, SESSIONS_TABLE]:
            self._flush_table(table)
        # Recordings without cameras or signals still get every table, so readers always find all of them
        if self._open(SESSIONS_TABLE) is not None:
            self.create_tables()

    def create_tables(self) -> None:
        """Create every missing table empty, e.g. before several writers append to them at once."""
        for table in TABLE_SCHEMAS:
            self._create_empty_table(table)

    def close(self) -> None:
        self.flush()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if exc_type is None:
            self.close()

    def _append_rows(self, table: str, rows: list[dict[str, Any]]) -> None:
        if not rows:
            return
        schema = TABLE_SCHEMAS[table]
        arrays = [
            lance.blob_array([row[name] for row in rows])
            if name in BLOB_COLUMNS
            # Columns a row leaves out are null
            else pa.array([row.get(name) for row in rows], type=schema.field(name).type)
            for name in schema.names
        ]
        batch = pa.record_batch(arrays, schema=schema)
        self._append_batch(table, batch)

    def _append_batch(self, table: str, batch: pa.RecordBatch) -> None:
        self._buffers[table].append(batch)
        self._buffered_rows[table] += batch.num_rows
        if (
            table != SESSIONS_TABLE
            and self._buffered_rows[table] >= self._max_buffered_rows
        ):
            self._flush_table(table)

    def _open(self, table: str) -> lance.LanceDataset | None:
        return open_existing_table(self.output_dir, table, self._storage_options)

    def _create_empty_table(self, table: str) -> None:
        if self._open(table) is not None:
            return
        lance.write_dataset(
            TABLE_SCHEMAS[table].empty_table(),
            self.table_uri(table),
            schema=TABLE_SCHEMAS[table],
            mode="create",
            storage_options=self._storage_options,
        )

    def _flush_table(self, table: str) -> None:
        batches = self._buffers[table]
        if not batches:
            return
        uri = self.table_uri(table)
        data = pa.Table.from_batches(batches, schema=TABLE_SCHEMAS[table])
        # Lance appends with optimistic concurrency, so several writers can add sessions at once
        lance.write_dataset(
            data,
            uri,
            schema=TABLE_SCHEMAS[table],
            mode="append",
            storage_options=self._storage_options,
        )
        logger.debug(f"Wrote {data.num_rows} rows to {uri}")
        self._buffers[table] = []
        self._buffered_rows[table] = 0
        if table == VIDEO_SEGMENTS_TABLE:
            self._buffered_video_bytes = 0


def _values_for_rust(
    values: Sequence[Sequence[float]] | np.ndarray,
) -> np.ndarray | list[list[float]]:
    """Hand numeric arrays to Rust as float64 rows; lists of rows (possibly ragged) go as they are."""
    if isinstance(values, np.ndarray):
        matrix = values.reshape(len(values), -1) if values.ndim != 2 else values
        return np.ascontiguousarray(matrix, dtype=np.float64)
    return [list(row) for row in values]
