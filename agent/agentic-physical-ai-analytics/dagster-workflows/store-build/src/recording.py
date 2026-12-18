"""
The Recording layer: each source's data converted, format by format, into the same tables.

The converters in converters/ write the recording-lance tables (sessions, episodes, signals,
timeseries, video_segments, video_frames, logs, point_clouds): a LeRobot v3 folder is one
session. Only LeRobot v3 has a converter today; a file format such as MCAP or RRD would make
each file in a folder one session. The tables keep the source's own
signal names, with times from each episode's start, and every camera as AV1 clips. Canonical then picks and names signals by
the experiment config the same way for every format.

Sessions belong to the raw data, not to an experiment, so experiments that read the same raw
folder share them, and a session already converted is skipped.
"""

import io
import itertools
from collections import defaultdict
from dataclasses import dataclass

import av
import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import store
from compute import available_cpus, parallel_map
from converters.lerobot_v3 import LeRobotConverter
from datasets import DatasetFolder, find_dataset_folders, source_root
from experiments import COMMAND_PREFIX, Experiment, Location, Source, get_experiment
from pyarrow import fs
from recording_lance import (
    RecordingLanceWriter,
    SessionContext,
    SessionDetails,
    begin_session,
    finish_session,
)
from recording_lance.schemas import TABLE_SCHEMAS

LAYER = "recording"
TABLES = tuple(TABLE_SCHEMAS)
ORIGINS = {"real": "real_world", "sim": "simulation"}

Converter = type[LeRobotConverter]


@dataclass(frozen=True)
class Format:
    converter: Converter
    # Suffix of each input file in a dataset folder; None when the folder itself is the input
    file_suffix: str | None


FORMATS: dict[str, Format] = {
    "lerobot_v3": Format(LeRobotConverter, None),
}


def quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def is_in(column: str, values: list[str]) -> str:
    return f"{column} IN ({', '.join(quote(value) for value in values)})"


def session_inputs(
    filesystem: fs.FileSystem,
    source: Source,
    dataset: DatasetFolder,
) -> list[tuple[str, str]]:
    """(session id, path) of each input in a dataset folder, named after where it sits in raw."""
    base = f"{source.fetch.raw_key}/{dataset.name}"
    suffix = FORMATS[source.format].file_suffix
    if suffix is None:
        return [(base, dataset.root)]
    return sorted(
        (f"{base}/{info.base_name}", info.path)
        for info in filesystem.get_file_info(fs.FileSelector(dataset.root))
        if info.type == fs.FileType.File and info.base_name.endswith(suffix)
    )


def writer() -> RecordingLanceWriter:
    return RecordingLanceWriter(
        store.layer_uri(LAYER),
        storage_options=store.storage_options() or None,
        video_threads=available_cpus(),
    )


@dataclass(frozen=True)
class SessionInput:
    experiment_id: str
    source_position: int
    domain: str
    session_id: str
    # Where the input sits on the store filesystem
    path: str

    def converter(self, recording: RecordingLanceWriter) -> LeRobotConverter:
        source = get_experiment(self.experiment_id).sources[self.source_position]
        filesystem, _ = store.filesystem()
        return FORMATS[source.format].converter(recording, filesystem)


EpisodeTask = tuple[SessionInput, int]


def convert_episode(task: EpisodeTask) -> None:
    """Convert one episode of a session; runs as a Ray task, reading only that episode's bytes."""
    session, episode_index = task
    with writer() as recording:
        converter = session.converter(recording)
        converter.convert_episodes(
            SessionContext(recording, session.session_id),
            session.path,
            converter.load(session.path),
            [episode_index],
        )


def dataset_folders(experiment: Experiment) -> list[tuple[int, Source, DatasetFolder]]:
    filesystem, store_root = store.filesystem()
    return [
        (position, source, dataset)
        for position, source in enumerate(experiment.sources)
        for dataset in find_dataset_folders(
            filesystem,
            source_root(store_root, source.fetch),
            source,
        )
    ]


def experiment_session_ids(experiment: Experiment) -> list[str]:
    filesystem, _ = store.filesystem()
    return [
        session_id
        for _, source, dataset in dataset_folders(experiment)
        for session_id, _ in session_inputs(filesystem, source, dataset)
    ]


def write_recording(experiment: Experiment) -> dict[str, dict[str, str | int]]:
    """Convert every session of the experiment not yet in the Recording layer, one Ray task per episode."""
    filesystem, _ = store.filesystem()
    started: list[tuple[SessionInput, SessionDetails, str]] = []
    tasks: list[EpisodeTask] = []
    # Tables are created up front, so the parallel tasks only ever append
    with writer() as recording:
        recording.create_tables()
        for position, source, dataset in dataset_folders(experiment):
            for session_id, path in session_inputs(filesystem, source, dataset):
                if not begin_session(recording, session_id):
                    continue
                session = SessionInput(
                    experiment.id,
                    position,
                    dataset.domain,
                    session_id,
                    path,
                )
                converter = session.converter(recording)
                metadata = converter.load(path)
                converter.write_signals(SessionContext(recording, session_id), metadata)
                started.append(
                    (session, converter.session_details(metadata), source.format),
                )
                tasks.extend(
                    (session, index) for index in converter.episode_indexes(metadata)
                )
    parallel_map(convert_episode, tasks)
    # Session rows last, once every episode is written
    with writer() as recording:
        for session, details, source_format in started:
            finish_session(
                recording,
                session.session_id,
                source_format,
                store.to_uri(session.path),
                details,
                origin=ORIGINS[session.domain],
            )
    sessions = experiment_session_ids(experiment)
    written: dict[str, dict[str, str | int]] = {}
    for table in TABLES:
        dataset = store.ensure_indexes(store.open_table(LAYER, table))
        written[table] = {
            "uri": dataset.uri,
            "version": dataset.version,
            "experiment_rows": dataset.count_rows(
                filter=is_in("_session_id", sessions),
            ),
            "sessions_converted_now": len(started),
        }
    return written


# Reading for Canonical


@dataclass
class RecordedEpisode:
    # Position within the dataset folder, which the experiment's split files refer to
    episode_index: int
    recording_episode_id: str
    task: str
    split: str | None
    length_frames: int
    fps: float
    attributes: dict[str, str]


@dataclass
class RecordedVideo:
    episode_index: int
    camera: str
    recording_episode_id: str
    recording_camera: str
    start_s: float
    end_s: float
    frames: int
    codec: str
    width: int
    height: int
    fps: float


@dataclass
class DatasetTables:
    episodes: list[RecordedEpisode]
    # episode_index, frame_index, t_s and one column per experiment signal
    frames: pa.Table
    videos: list[RecordedVideo]


def matrix(values: np.ndarray, location: Location, frames: int) -> np.ndarray:
    """Take one signal out of a recording signal: a scalar per sample, or one index of a vector."""
    array = np.asarray(values).reshape(frames, -1)
    if location.index is None:
        if array.shape[1] != 1:
            message = f"{location.path} is a vector; give the index of the signal"
            raise ValueError(message)
        return array[:, 0]
    if location.index >= array.shape[1]:
        message = (
            f"{location.path} has {array.shape[1]} values, no index {location.index}"
        )
        raise ValueError(message)
    return array[:, location.index]


Series = tuple[np.ndarray, np.ndarray]


def read_series(where: str, signals: list[str]) -> dict[tuple[str, str], Series]:
    """(timestamps, values with one row per timestamp) of each episode's signals."""
    table = (
        store.open_table(LAYER, "timeseries")
        .to_table(
            columns=["_episode_id", "signal", "_relative_time_ns", "values"],
            filter=f"{where} AND {is_in('signal', signals)}",
        )
        .sort_by(
            [
                ("_episode_id", "ascending"),
                ("signal", "ascending"),
                ("_relative_time_ns", "ascending"),
            ],
        )
    )
    keys = list(
        zip(
            table["_episode_id"].to_pylist(),
            table["signal"].to_pylist(),
            strict=True,
        ),
    )
    timestamps = table["_relative_time_ns"].to_numpy()
    series: dict[tuple[str, str], Series] = {}
    start = 0
    for key, group in itertools.groupby(keys):
        length = len(list(group))
        rows = table["values"].slice(start, length)
        values = pc.list_flatten(rows).to_numpy(zero_copy_only=False)
        series[key] = (timestamps[start : start + length], values.reshape(length, -1))
        start += length
    return series


def sample(series: Series, location: Location, grid_ns: np.ndarray) -> np.ndarray:
    """Return a signal at the frame times, interpolating signals logged at other times."""
    timestamps, values = series
    column = matrix(values, location, len(timestamps)).astype(np.float64)
    if np.array_equal(timestamps, grid_ns):
        return column
    return np.interp(grid_ns, timestamps, column)


def read_dataset(
    experiment: Experiment,
    source: Source,
    dataset: DatasetFolder,
) -> DatasetTables:
    """
    Read one dataset folder's sessions into frames, episodes and videos.

    Frames are at the times of the experiment's first state signal, and t_s counts from the
    episode's start, so every format gives the same frames table.
    """
    filesystem, _ = store.filesystem()
    session_ids = [sid for sid, _ in session_inputs(filesystem, source, dataset)]
    where = is_in("_session_id", session_ids)
    sessions = {
        row["_session_id"]: row
        for row in store.open_table(LAYER, "sessions")
        .to_table(filter=where)
        .to_pylist()
    }
    missing = [sid for sid in session_ids if sid not in sessions]
    if missing:
        message = f"Not in the Recording layer yet, materialize it first: {missing[:5]}"
        raise ValueError(message)
    order = {sid: position for position, sid in enumerate(session_ids)}
    recorded = sorted(
        store.open_table(LAYER, "episodes").to_table(filter=where).to_pylist(),
        key=lambda row: (order[row["_session_id"]], row["episode_index"]),
    )

    locations = [
        location
        for signal in experiment.signals
        for location in (signal.state, signal.command)
        if location is not None
    ]
    grid_signal = experiment.signals[0].state.path
    series = read_series(where, sorted({location.path for location in locations}))

    episodes: list[RecordedEpisode] = []
    frame_parts: list[pa.Table] = []
    for index, row in enumerate(recorded):
        recording_episode_id = row["_episode_id"]
        grid = series.get((recording_episode_id, grid_signal))
        if grid is None:
            message = f"{recording_episode_id} has no {grid_signal} samples"
            raise ValueError(message)
        grid_ns = grid[0]
        t_s = grid_ns / 1e9
        session = sessions[row["_session_id"]]
        fps = session["frame_rate_hz"] or (
            (len(t_s) - 1) / (t_s[-1] - t_s[0]) if len(t_s) > 1 else 0.0
        )
        columns: dict[str, pa.Array] = {}
        for signal in experiment.signals:
            pairs = [(signal.column, signal.state)]
            if signal.command is not None:
                pairs.append((COMMAND_PREFIX + signal.column, signal.command))
            for column, location in pairs:
                found = series.get((recording_episode_id, location.path))
                if found is None:
                    message = f"{recording_episode_id} has no {location.path} samples"
                    raise ValueError(message)
                columns[column] = pa.array(
                    sample(found, location, grid_ns).astype(np.float32),
                )
        frame_parts.append(
            pa.table(
                {
                    "episode_index": pa.array([index] * len(t_s), pa.int64()),
                    "frame_index": pa.array(np.arange(len(t_s)), pa.int64()),
                    "t_s": pa.array(t_s, pa.float64()),
                    **columns,
                },
            ),
        )
        episodes.append(
            RecordedEpisode(
                episode_index=index,
                recording_episode_id=recording_episode_id,
                task=row["task"] or "",
                split=row["split"],
                length_frames=len(t_s),
                fps=float(fps),
                attributes={"robot_type": session["platform_type"] or ""},
            ),
        )

    videos = read_videos(where, experiment, episodes)
    return DatasetTables(
        episodes=episodes,
        frames=pa.concat_tables(frame_parts) if frame_parts else pa.table({}),
        videos=videos,
    )


def read_videos(
    where: str,
    experiment: Experiment,
    episodes: list[RecordedEpisode],
) -> list[RecordedVideo]:
    """Summarize each episode camera's clips; the clips themselves stay in the Recording layer."""
    cameras = {camera.source: camera.name for camera in experiment.cameras}
    if not cameras:
        return []
    segments = (
        store.open_table(LAYER, "video_segments")
        .to_table(
            columns=[
                "_episode_id",
                "camera",
                "_relative_time_ns",
                "_duration_ns",
                "_frame_count",
                "_codec",
                "width_px",
                "height_px",
            ],
            filter=f"{where} AND {is_in('camera', sorted(cameras))}",
        )
        .to_pylist()
    )
    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for segment in segments:
        grouped[(segment["_episode_id"], segment["camera"])].append(segment)
    videos = []
    for episode in episodes:
        for source_camera, camera in cameras.items():
            parts = grouped.get((episode.recording_episode_id, source_camera))
            if not parts:
                continue
            start_ns = min(part["_relative_time_ns"] for part in parts)
            end_ns = max(
                part["_relative_time_ns"] + part["_duration_ns"] for part in parts
            )
            frames = sum(part["_frame_count"] for part in parts)
            duration_s = (end_ns - start_ns) / 1e9
            videos.append(
                RecordedVideo(
                    episode_index=episode.episode_index,
                    camera=camera,
                    recording_episode_id=episode.recording_episode_id,
                    recording_camera=source_camera,
                    start_s=start_ns / 1e9,
                    end_s=end_ns / 1e9,
                    frames=frames,
                    codec=parts[0]["_codec"],
                    width=parts[0]["width_px"],
                    height=parts[0]["height_px"],
                    fps=(frames - 1) / duration_s if duration_s > 0 else episode.fps,
                ),
            )
    return videos


# Reading video


def decode_frames_at(
    recording_episode_id: str,
    camera: str,
    times_ns: list[int],
) -> dict[int, np.ndarray]:
    """Return the RGB frame shown at each time in the episode: the last frame at or before it."""
    frames = (
        store.open_table(LAYER, "video_frames")
        .to_table(
            columns=["_relative_time_ns", "_segment_id", "_clip_time_ns"],
            filter=f"_episode_id = {quote(recording_episode_id)} AND camera = {quote(camera)}",
        )
        .sort_by("_relative_time_ns")
    )
    if len(frames) == 0 or not times_ns:
        return {}
    frame_times = frames["_relative_time_ns"].to_numpy()
    segment_ids = frames["_segment_id"].to_pylist()
    # MP4 keeps whole microseconds
    clip_us = frames["_clip_time_ns"].to_numpy() // 1_000
    # Which frame of which clip each requested time shows
    wanted: dict[str, dict[int, list[int]]] = defaultdict(lambda: defaultdict(list))
    for time_ns in sorted(set(times_ns)):
        position = max(int(np.searchsorted(frame_times, time_ns, side="right")) - 1, 0)
        wanted[segment_ids[position]][int(clip_us[position])].append(time_ns)

    segments = store.open_table(LAYER, "video_segments")
    rows = segments.to_table(
        columns=["_segment_id"],
        filter=is_in("_segment_id", sorted(wanted)),
        with_row_id=True,
    )
    found: dict[int, np.ndarray] = {}
    for segment_id, row_id in zip(
        rows["_segment_id"].to_pylist(),
        rows["_rowid"].to_pylist(),
        strict=True,
    ):
        blob = segments.take_blobs("_clip", ids=[row_id])[0]
        with blob:
            clip = blob.read()
        frames_wanted = wanted[segment_id]
        with av.open(io.BytesIO(clip)) as container:
            stream = container.streams.video[0]
            stream.codec_context.thread_type = "AUTO"
            for time_us, times in sorted(frames_wanted.items()):
                # Jump to the keyframe before it, at most 1 s back, instead of decoding the clip
                # from the start
                container.seek(
                    round(time_us / 1e6 / stream.time_base),
                    stream=stream,
                )
                for frame in container.decode(stream):
                    if frame.time is None or round(frame.time * 1_000_000) < time_us:
                        continue
                    image = frame.to_ndarray(format="rgb24")
                    for time_ns in times:
                        found[time_ns] = image
                    break
    return found
