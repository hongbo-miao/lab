"""
LeRobot v3 datasets into the Recording layer: a dataset folder is one session.

Files are read through a pyarrow filesystem, local or an object store, and each episode reads only
its own rows and its own stretch of the shared MP4s, so episodes convert in parallel.
"""

import json
import logging
import posixpath
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import av
import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from pyarrow import fs
from recording_lance import (
    RecordingLanceWriter,
    SessionContext,
    SessionDetails,
    VideoWriter,
    convert_session,
    decode_encoded_image,
)

logger = logging.getLogger(__name__)

SOURCE_FORMAT = "lerobot_v3"
INFO_PATH = "meta/info.json"
TASKS_PATH = "meta/tasks.parquet"
EPISODES_DIR = "meta/episodes"
# Bookkeeping columns every LeRobot data file has
INDEX_COLUMNS = frozenset(
    {"timestamp", "frame_index", "episode_index", "index", "task_index"},
)
NUMERIC_DTYPES = frozenset(
    {
        "float16",
        "float32",
        "float64",
        "int8",
        "int16",
        "int32",
        "int64",
        "uint8",
        "bool",
    },
)
# Half a frame at 1000 frames per second, to absorb float rounding in video timestamps
TIMESTAMP_TOLERANCE_SECONDS = 0.0005


@dataclass(frozen=True)
class LeRobotMetadata:
    info: dict[str, Any]
    tasks: dict[int, str]
    episodes: list[dict[str, Any]]

    @property
    def frame_rate_hz(self) -> float:
        return float(self.info["fps"])

    @property
    def features(self) -> dict[str, dict[str, Any]]:
        return self.info["features"]

    def keys_with_dtype(self, dtypes: set[str] | frozenset[str]) -> list[str]:
        return [
            key
            for key, feature in self.features.items()
            if feature["dtype"] in dtypes and key not in INDEX_COLUMNS
        ]


def _value_names(feature: dict[str, Any]) -> list[str] | None:
    names = feature.get("names")
    if isinstance(names, dict):
        # e.g. {"motors": ["shoulder", "elbow"]}
        names = next(iter(names.values()), None)
    if isinstance(names, list) and all(isinstance(name, str) for name in names):
        return names
    return None


def signal_role(key: str) -> str | None:
    """LeRobot names what the robot sensed observation.* and what it was told to do action."""
    if key == "action" or key.startswith("action."):
        return "action"
    if key.startswith("observation."):
        return "observation"
    return None


def episode_splits(info: dict[str, Any]) -> dict[int, str]:
    """Each episode's split from info.json, where a split is a range such as "0:40"."""
    splits: dict[int, str] = {}
    for name, span in (info.get("splits") or {}).items():
        start, _, end = str(span).partition(":")
        if start.isdigit() and end.isdigit():
            splits.update(dict.fromkeys(range(int(start), int(end)), name))
    return splits


def load_metadata(filesystem: fs.FileSystem, root: str) -> LeRobotMetadata:
    with filesystem.open_input_stream(f"{root}/{INFO_PATH}") as stream:
        info = json.loads(stream.read())
    version = str(info.get("codebase_version", ""))
    if not version.startswith("v3"):
        msg = f"{root} is LeRobot {version or 'unknown version'}, expected v3.x"
        raise ValueError(msg)
    storage_format = info.get("storage_format")
    if storage_format not in {None, "lerobot"}:
        msg = f"LeRobot storage_format {storage_format!r} is not supported, only the Parquet/MP4 layout"
        raise ValueError(msg)

    tasks: dict[int, str] = {}
    tasks_path = f"{root}/{TASKS_PATH}"
    if filesystem.get_file_info(tasks_path).type == fs.FileType.File:
        # Written from pandas with the task string as the index, so it comes back as a "task" column
        for row in pq.read_table(tasks_path, filesystem=filesystem).to_pylist():
            task = row.get("task") or row.get("__index_level_0__")
            tasks[int(row["task_index"])] = str(task)

    episode_files = sorted(
        info.path
        for info in filesystem.get_file_info(
            fs.FileSelector(f"{root}/{EPISODES_DIR}", recursive=True),
        )
        if info.type == fs.FileType.File
        and posixpath.basename(info.path).startswith("file-")
        and info.path.endswith(".parquet")
    )
    episodes = [
        row
        for path in episode_files
        for row in pq.read_table(path, filesystem=filesystem).to_pylist()
    ]
    episodes.sort(key=lambda episode: episode["episode_index"])
    return LeRobotMetadata(info=info, tasks=tasks, episodes=episodes)


def _column_to_matrix(column: pa.ChunkedArray | pa.Array) -> np.ndarray:
    array = column.combine_chunks() if isinstance(column, pa.ChunkedArray) else column
    num_rows = len(array)
    while (
        pa.types.is_list(array.type)
        or pa.types.is_large_list(array.type)
        or pa.types.is_fixed_size_list(
            array.type,
        )
    ):
        array = pc.list_flatten(array)
    flat = array.to_numpy(zero_copy_only=False).astype(np.float64)
    return flat.reshape(num_rows, -1) if num_rows else flat.reshape(0, 0)


def _path_in_dataset(root: str, relative_path: str) -> str:
    """Resolve a path from info.json, refusing one that points outside the dataset."""
    path = posixpath.normpath(f"{root}/{relative_path}")
    if not path.startswith(f"{posixpath.normpath(root)}/"):
        msg = f"{relative_path!r} from info.json points outside {root}"
        raise ValueError(msg)
    return path


def _seconds_to_ns(seconds: np.ndarray) -> np.ndarray:
    # LeRobot stores timestamps as float32 seconds, so round to whole microseconds to drop float noise
    return np.round(seconds * 1e6).astype(np.int64) * 1_000


class LeRobotConverter:
    def __init__(
        self,
        writer: RecordingLanceWriter,
        filesystem: fs.FileSystem | None = None,
    ) -> None:
        self._writer = writer
        self._filesystem = filesystem or fs.LocalFileSystem()

    def convert(
        self,
        root: str,
        session_id: str | None = None,
        origin: str | None = None,
        platform_id: str | None = None,
        source_uri: str | None = None,
    ) -> str | None:
        """Convert one LeRobot v3 dataset into one session in this process."""

        def read(context: SessionContext) -> SessionDetails:
            metadata = self.load(root)
            self.write_signals(context, metadata)
            self.convert_episodes(
                context,
                root,
                metadata,
                self.episode_indexes(metadata),
            )
            return self.session_details(metadata)

        return convert_session(
            self._writer,
            source_format=SOURCE_FORMAT,
            input_path=Path(root),
            read=read,
            session_id=session_id,
            origin=origin,
            platform_id=platform_id,
            source_uri=source_uri,
        )

    def load(self, root: str) -> LeRobotMetadata:
        return load_metadata(self._filesystem, root)

    @staticmethod
    def episode_indexes(metadata: LeRobotMetadata) -> list[int]:
        return [int(episode["episode_index"]) for episode in metadata.episodes]

    @staticmethod
    def write_signals(context: SessionContext, metadata: LeRobotMetadata) -> None:
        for key in metadata.keys_with_dtype(NUMERIC_DTYPES):
            feature = metadata.features[key]
            context.write_signal(
                key,
                feature["dtype"],
                _value_names(feature),
                role=signal_role(key),
            )

    @staticmethod
    def session_details(metadata: LeRobotMetadata) -> SessionDetails:
        return SessionDetails(
            platform_type=metadata.info.get("robot_type"),
            frame_rate_hz=metadata.frame_rate_hz,
            metadata={
                "codebase_version": metadata.info.get("codebase_version"),
                "features": metadata.features,
                "total_episodes": len(metadata.episodes),
                "tasks": metadata.tasks,
            },
        )

    def convert_episodes(
        self,
        context: SessionContext,
        root: str,
        metadata: LeRobotMetadata,
        episode_indexes: list[int],
    ) -> None:
        """Write the rows, images and videos of these episodes, reading only their part of each file."""
        wanted = set(episode_indexes)
        episodes = [
            episode
            for episode in metadata.episodes
            if int(episode["episode_index"]) in wanted
        ]
        numeric_keys = metadata.keys_with_dtype(NUMERIC_DTYPES)
        for (chunk_index, file_index), group in _by_file(episodes, "data").items():
            data = pq.read_table(
                _path_in_dataset(
                    root,
                    metadata.info["data_path"].format(
                        chunk_index=chunk_index,
                        file_index=file_index,
                    ),
                ),
                filesystem=self._filesystem,
                filters=[
                    ("episode_index", "in", [int(e["episode_index"]) for e in group]),
                ],
            )
            for episode in group:
                rows = data.filter(
                    pc.equal(
                        data.column("episode_index"),
                        int(episode["episode_index"]),
                    ),
                )
                self._convert_episode(context, metadata, episode, rows, numeric_keys)

        for key in metadata.keys_with_dtype({"video"}):
            for (chunk_index, file_index), group in _by_file(
                episodes,
                f"videos/{key}",
            ).items():
                video_path = _path_in_dataset(
                    root,
                    metadata.info["video_path"].format(
                        video_key=key,
                        chunk_index=chunk_index,
                        file_index=file_index,
                    ),
                )
                group.sort(
                    key=lambda episode: float(episode[f"videos/{key}/from_timestamp"]),
                )
                with self._filesystem.open_input_file(video_path) as file:
                    _split_video_by_episode(context, file, key, group)

    def _convert_episode(
        self,
        context: SessionContext,
        metadata: LeRobotMetadata,
        episode: dict[str, Any],
        rows: pa.Table,
        numeric_keys: list[str],
    ) -> None:
        episode_index = int(episode["episode_index"])
        # LeRobot timestamps already count from each episode's start
        relative_time_ns = _seconds_to_ns(
            rows.column("timestamp").to_numpy().astype(np.float64),
        )

        for key in numeric_keys:
            if key in rows.column_names:
                context.write_timeseries(
                    episode_index,
                    key,
                    relative_time_ns,
                    _column_to_matrix(rows.column(key)),
                )

        for key in metadata.keys_with_dtype({"image"}):
            if key in rows.column_names:
                with context.open_video(episode_index, key) as video:
                    for frame_time_ns, image in zip(
                        relative_time_ns.tolist(),
                        rows.column(key).to_pylist(),
                        strict=True,
                    ):
                        data = image.get("bytes") if isinstance(image, dict) else None
                        if data:
                            video.add_frame(
                                frame_time_ns,
                                decode_encoded_image(data),
                            )

        tasks = episode.get("tasks") or []
        context.write_episode(
            episode_index,
            task="; ".join(tasks) if tasks else None,
            duration_ns=int(relative_time_ns.max()) if len(relative_time_ns) else None,
            frame_count=int(episode.get("length", len(relative_time_ns))),
            split=episode_splits(metadata.info).get(episode_index),
        )


def _by_file(
    episodes: list[dict[str, Any]],
    prefix: str,
) -> dict[tuple[int, int], list[dict[str, Any]]]:
    """Group episodes by the chunk and file that hold them, e.g. prefix data or videos/<key>."""
    groups: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
    for episode in episodes:
        groups[
            (
                int(episode[f"{prefix}/chunk_index"]),
                int(episode[f"{prefix}/file_index"]),
            )
        ].append(episode)
    return dict(sorted(groups.items()))


def _split_video_by_episode(
    context: SessionContext,
    file: pa.NativeFile,
    key: str,
    episodes: list[dict[str, Any]],
) -> None:
    position = 0
    video: VideoWriter | None = None
    with av.open(file) as container:
        stream = container.streams.video[0]
        stream.codec_context.thread_type = "AUTO"
        # Start at the keyframe before the first episode, reading only that stretch of the file
        first_s = float(episodes[0][f"videos/{key}/from_timestamp"])
        if first_s > 0 and stream.time_base is not None:
            container.seek(round(first_s / stream.time_base), stream=stream)
        for frame in container.decode(stream):
            if frame.time is None:
                continue
            # Close episodes whose window ended before this frame
            while (
                position < len(episodes)
                and frame.time
                >= float(
                    episodes[position][f"videos/{key}/to_timestamp"],
                )
                - TIMESTAMP_TOLERANCE_SECONDS
            ):
                if video is not None:
                    video.close()
                    video = None
                position += 1
            if position >= len(episodes):
                break
            episode = episodes[position]
            from_s = float(episode[f"videos/{key}/from_timestamp"])
            if frame.time < from_s - TIMESTAMP_TOLERANCE_SECONDS:
                continue
            if video is None:
                video = context.open_video(int(episode["episode_index"]), key)
            relative_time_ns = int(_seconds_to_ns(np.array([frame.time - from_s]))[0])
            video.add_frame(relative_time_ns, frame.to_ndarray(format="rgb24"))
    if video is not None:
        video.close()
