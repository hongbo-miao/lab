"""
The conversion flow every converter shares.

A converter only reads its format and reports what it finds through a SessionContext.
Times are relative: nanoseconds from the episode's start, whatever the format's own clock.
Session IDs, episode IDs, skipping existing sessions, and writing the session row last
all happen here, so every format follows the same rules.
"""

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from recording_lance.schemas import make_episode_id
from recording_lance.writer import (
    Episode,
    LogLine,
    PointCloud,
    RecordingLanceWriter,
    Session,
    Signal,
    VideoWriter,
)

logger = logging.getLogger(__name__)

# Formats without episode boundaries (MCAP, RRD) store each file as this one episode
SINGLE_EPISODE_INDEX = 0


@dataclass(frozen=True)
class SessionDetails:
    """What a converter learned about the session while reading it."""

    platform_type: str | None = None
    frame_rate_hz: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class SessionContext:
    """Write one session's episodes, signals, samples and videos."""

    def __init__(self, writer: RecordingLanceWriter, session_id: str) -> None:
        self._writer = writer
        self.session_id = session_id
        self._episodes: set[int] = set()
        self._signals: set[str] = set()
        self._cameras: set[str] = set()

    @property
    def episode_count(self) -> int:
        return len(self._episodes)

    @property
    def signal_count(self) -> int:
        return len(self._signals)

    @property
    def camera_count(self) -> int:
        return len(self._cameras)

    def episode_id(self, episode_index: int) -> str:
        return make_episode_id(self.session_id, episode_index)

    def write_episode(
        self,
        episode_index: int,
        task: str | None = None,
        duration_ns: int | None = None,
        frame_count: int | None = None,
        split: str | None = None,
    ) -> None:
        self._episodes.add(episode_index)
        self._writer.write_episode(
            Episode(
                episode_id=self.episode_id(episode_index),
                session_id=self.session_id,
                episode_index=episode_index,
                task=task,
                split=split,
                duration_ns=duration_ns,
                frame_count=frame_count,
            ),
        )

    def write_signal(
        self,
        signal: str,
        source_message_type: str | None = None,
        value_names: list[str] | None = None,
        role: str | None = None,
        unit: str | None = None,
    ) -> None:
        self._signals.add(signal)
        self._writer.write_signal(
            Signal(
                session_id=self.session_id,
                signal=signal,
                source_message_type=source_message_type,
                value_names=value_names,
                role=role,
                unit=unit,
            ),
        )

    def write_timeseries(
        self,
        episode_index: int,
        signal: str,
        relative_time_ns: Sequence[int] | np.ndarray,
        values: Sequence[Sequence[float]] | np.ndarray,
    ) -> None:
        self._writer.write_timeseries(
            self.session_id,
            self.episode_id(episode_index),
            signal,
            relative_time_ns,
            values,
        )

    def write_logs(self, episode_index: int, lines: Sequence[LogLine]) -> None:
        self._writer.write_logs(self.session_id, self.episode_id(episode_index), lines)

    def write_point_clouds(
        self,
        episode_index: int,
        clouds: Sequence[PointCloud],
    ) -> None:
        self._writer.write_point_clouds(
            self.session_id,
            self.episode_id(episode_index),
            clouds,
        )

    def open_video(self, episode_index: int, camera: str) -> VideoWriter:
        self._cameras.add(camera)
        return self._writer.open_video(
            self.session_id,
            self.episode_id(episode_index),
            camera,
        )


def default_session_id(input_path: Path) -> str:
    """Use a directory's name or a file's name without its extension."""
    return input_path.name if input_path.is_dir() else input_path.stem


def begin_session(writer: RecordingLanceWriter, session_id: str) -> bool:
    """Return False when the session exists; otherwise delete what an interrupted conversion left."""
    if writer.has_session(session_id):
        logger.warning(
            f"Session {session_id} already exists in {writer.output_dir}, skipping",
        )
        return False
    writer.remove_incomplete_session(session_id)
    return True


def finish_session(
    writer: RecordingLanceWriter,
    session_id: str,
    source_format: str,
    source_uri: str,
    details: SessionDetails,
    origin: str | None = None,
    platform_id: str | None = None,
) -> None:
    """Write the session row, last, so a session only exists once all its data is written."""
    writer.write_session(
        Session(
            session_id=session_id,
            source_format=source_format,
            source_uri=source_uri,
            origin=origin,
            platform_id=platform_id,
            platform_type=details.platform_type,
            frame_rate_hz=details.frame_rate_hz,
            metadata=details.metadata,
        ),
    )
    writer.flush()


def convert_session(
    writer: RecordingLanceWriter,
    source_format: str,
    input_path: Path,
    read: Callable[[SessionContext], SessionDetails],
    session_id: str | None = None,
    origin: str | None = None,
    platform_id: str | None = None,
    source_uri: str | None = None,
) -> str | None:
    """
    Convert one input into one session, in this process.

    source_uri is where the input came from when it was copied to input_path first.
    Returns the session ID, or None when the session already exists and was skipped.
    """
    session_id = session_id or default_session_id(input_path)
    if not begin_session(writer, session_id):
        return None
    context = SessionContext(writer, session_id)
    details = read(context)
    finish_session(
        writer,
        session_id,
        source_format,
        source_uri or str(input_path.resolve()),
        details,
        origin=origin,
        platform_id=platform_id,
    )
    logger.info(
        f"Converted {input_path} into session {session_id}: "
        f"{context.episode_count} episodes, {context.signal_count} signals, "
        f"{context.camera_count} cameras",
    )
    return session_id
