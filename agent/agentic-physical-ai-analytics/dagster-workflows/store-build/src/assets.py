"""
Raw, Recording, Canonical and Derived assets, one partition per experiment.

Canonical and Derived tables are shared by all experiments and carry _experiment_id;
materializing a partition replaces only that experiment's rows. Recording tables hold sessions,
shared by every experiment reading the same raw data (recording.py). Nothing here knows a
platform, a source or a raw format: those come from the experiment config (experiments.py), the
fetchers and the converters.
"""

import itertools
import json
import re
from collections import defaultdict
from collections.abc import Iterator
from datetime import UTC, datetime
from functools import cache

import dagster as dg
import lance
import numpy as np
import pairing
import pyarrow as pa
import recording
import store
from compute import JobRunner, available_cpus, parallel_map
from datasets import DatasetFolder, find_dataset_folders, read_json, source_root
from experiments import (
    Experiment,
    database_url,
    get_experiment,
    load_experiments,
    read_experiments,
    seed_database,
)
from fetchers import fetch_source
from pyarrow import fs
from segmentation import segmenter
from video_embeddings import EMBEDDING_DIMENSION, Embedder, normalize

RAW_COMPLETE_MARKER = "_COMPLETE"

# One partition per experiment in the metadata database, added at run time, so a new experiment
# needs no code change or reload
EXPERIMENT_PARTITIONS = "experiments"
experiment_partitions = dg.DynamicPartitionsDefinition(name=EXPERIMENT_PARTITIONS)
EXPERIMENTS_KEY = dg.AssetKey(["metadata", "experiments"])


def new_experiment_ids(instance: dg.DagsterInstance) -> list[str]:
    """Experiments that have no partition yet."""
    known = set(instance.get_dynamic_partitions(EXPERIMENT_PARTITIONS))
    return [e.id for e in read_experiments() if e.id not in known]


# Metadata


@dg.asset(key=EXPERIMENTS_KEY, group_name="metadata", code_version="1")
def metadata_experiments(context: dg.AssetExecutionContext) -> dg.MaterializeResult:
    """Seed the metadata database with the experiment configs it lacks, and give each experiment a partition."""
    url = database_url()
    seeded = seed_database(url) if url else []
    added = new_experiment_ids(context.instance)
    context.instance.add_dynamic_partitions(EXPERIMENT_PARTITIONS, added)
    return dg.MaterializeResult(
        metadata={
            "seeded": dg.MetadataValue.json(seeded),
            "partitions_added": dg.MetadataValue.json(added),
        },
    )


@dg.sensor(
    minimum_interval_seconds=60,
    default_status=dg.DefaultSensorStatus.RUNNING,
)
def experiment_partitions_sensor(
    context: dg.SensorEvaluationContext,
) -> dg.SensorResult:
    """Give each experiment that people or the app add to the metadata database a partition."""
    new = new_experiment_ids(context.instance)
    return dg.SensorResult(
        dynamic_partitions_requests=[experiment_partitions.build_add_request(new)]
        if new
        else [],
    )


def table_metadata(
    dataset: lance.LanceDataset,
    experiment_id: str,
) -> dict[str, str | int]:
    """Plain values, so a Pipes job can report them as well as an asset."""
    return {
        "uri": dataset.uri,
        "lance_version": dataset.version,
        "rows": dataset.count_rows(),
        "experiment_rows": dataset.count_rows(
            filter=f"_experiment_id = '{experiment_id}'",
        ),
    }


def with_experiment(table: pa.Table, experiment_id: str) -> pa.Table:
    return table.add_column(
        0,
        "_experiment_id",
        pa.array([experiment_id] * len(table), pa.string()),
    )


def with_producer_version(table: pa.Table, producer_version: str) -> pa.Table:
    return table.append_column(
        "_producer_version",
        pa.array([producer_version] * len(table), pa.string()),
    )


def frames_by_episode(frames: pa.Table) -> dict[str, pa.Table]:
    if len(frames) == 0:
        return {}
    frames = frames.sort_by(
        [("_episode_id", "ascending"), ("frame_index", "ascending")],
    )
    episode_ids = frames["_episode_id"].to_numpy(zero_copy_only=False)
    boundaries = np.flatnonzero(episode_ids[1:] != episode_ids[:-1]) + 1
    starts = [0, *boundaries.tolist()]
    ends = [*boundaries.tolist(), len(frames)]
    return {
        episode_ids[start]: frames.slice(start, end - start)
        for start, end in zip(starts, ends, strict=True)
    }


def episode_id(experiment_id: str, dataset: DatasetFolder, index: int) -> str:
    leaf = dataset.name.rstrip("/").rsplit("/", 1)[-1]
    return f"{experiment_id}/{dataset.domain}/{leaf}/ep_{index:04d}"


def task_family(task: str, choices: list[str]) -> str:
    lowered = task.lower()
    return next((choice for choice in choices if choice in lowered), "other")


def variant(dataset_name: str, pattern: str | None) -> str:
    if not pattern:
        return ""
    match = re.search(pattern, dataset_name.rsplit("/", 1)[-1])
    return match.group(1) if match else ""


# Raw


@dg.asset(
    key=["raw", "files"],
    group_name="raw",
    deps=[EXPERIMENTS_KEY],
    partitions_def=experiment_partitions,
    code_version="3",
)
def raw_files(context: dg.AssetExecutionContext) -> dg.MaterializeResult:
    """Copy each source of the experiment, unchanged and at a pinned version, into the store."""
    experiment = get_experiment(context.partition_key)
    filesystem, store_root = store.filesystem()
    sources = {}
    for source in experiment.sources:
        destination = source_root(store_root, source.fetch)
        marker = f"{destination}/{RAW_COMPLETE_MARKER}"
        if filesystem.get_file_info(marker).type == fs.FileType.File:
            context.log.info(
                f"The raw layer already holds {source.name} {source.fetch.folder}",
            )
        else:
            fetch_source(source.fetch, filesystem, destination)
            with filesystem.open_output_stream(marker) as stream:
                stream.write(datetime.now(UTC).isoformat().encode())
        index = store.raw_index_path(source.fetch.raw_key)
        if filesystem.get_file_info(index).type != fs.FileType.File:
            if isinstance(filesystem, fs.LocalFileSystem):
                filesystem.create_dir(index.rsplit("/", 1)[0], recursive=True)
            entry = {"raw_key": source.fetch.raw_key, "experiment_id": experiment.id}
            with filesystem.open_output_stream(index) as stream:
                stream.write(json.dumps(entry).encode())
        folders = find_dataset_folders(filesystem, destination, source)
        sources[source.name] = {
            "uri": store.to_uri(destination),
            "fetch": source.fetch.kind,
            "format": source.format,
            "datasets": [f"{f.domain}: {f.name}" for f in folders],
        }
    return dg.MaterializeResult(metadata={"sources": dg.MetadataValue.json(sources)})


# Recording

RECORDING_CODE_VERSION = "2"


@dg.multi_asset(
    specs=[
        dg.AssetSpec(
            ["recording", name],
            deps=[raw_files],
            group_name="recording",
            code_version=RECORDING_CODE_VERSION,
        )
        for name in recording.TABLES
    ],
    partitions_def=experiment_partitions,
)
def recording_tables(
    context: dg.AssetExecutionContext,
    compute: JobRunner,
) -> Iterator[dg.MaterializeResult]:
    """Convert the experiment's raw data with the converter for its format, as a Ray job (jobs/recording.py)."""
    invocation = compute.run(
        context,
        "jobs.recording",
        {"experiment_id": context.partition_key},
        # Re-encoding every camera to AV1 takes far longer than the other jobs
        deadline_s=6 * 3600,
    )
    yield from invocation.get_results()


# Canonical

CANONICAL_CODE_VERSION = "7"
CANONICAL_TABLES = (
    "experiments",
    "episodes",
    "frames",
    "video_refs",
    "signal_dictionary",
)
EXPERIMENTS_SCHEMA = pa.schema(
    [
        ("_experiment_id", pa.string()),
        ("name", pa.string()),
        ("description", pa.string()),
        ("platform", pa.string()),
        ("platform_category", pa.string()),
        ("sources", pa.list_(pa.string())),
        ("signals", pa.list_(pa.string())),
        ("cameras", pa.list_(pa.string())),
        ("segmentation", pa.string()),
        ("pairing_signals", pa.list_(pa.string())),
        ("pairing_group_by", pa.string()),
        ("comparison_signals", pa.list_(pa.string())),
        ("idle_phases", pa.list_(pa.string())),
        ("config", pa.string()),
        # The raw/<raw key>/ folders this experiment reads, so store upkeep can tell unused raw data
        ("raw_keys", pa.list_(pa.string())),
    ],
)


def experiment_row(experiment: Experiment) -> pa.Table:
    return pa.Table.from_pylist(
        [
            {
                "_experiment_id": experiment.id,
                "name": experiment.name,
                "description": experiment.description,
                "platform": experiment.platform.name,
                "platform_category": experiment.platform.category,
                "sources": [
                    f"{s.name} ({s.format} via {s.fetch.kind}, {s.fetch.folder})"
                    for s in experiment.sources
                ],
                "signals": experiment.columns(),
                "cameras": [camera.name for camera in experiment.cameras],
                "segmentation": experiment.segmentation.method,
                "pairing_signals": experiment.pairing.signals,
                "pairing_group_by": experiment.pairing.group_by,
                "comparison_signals": experiment.comparison.signals,
                "idle_phases": experiment.comparison.idle_phases,
                "config": experiment.model_dump_json(),
                "raw_keys": [source.fetch.raw_key for source in experiment.sources],
            },
        ],
        schema=EXPERIMENTS_SCHEMA,
    )


def read_splits(
    filesystem: fs.FileSystem,
    root: str,
    experiment: Experiment,
    source_index: int,
) -> list[tuple[set[str], str, set[int]]]:
    return [
        (
            set(rule.domains),
            rule.split,
            set(read_json(filesystem, f"{root}/{rule.file}")[rule.key]),
        )
        for rule in experiment.sources[source_index].splits
    ]


def episode_rows(
    experiment: Experiment,
    source_name: str,
    source_format: str,
    source_version: str,
    dataset: DatasetFolder,
    tables: recording.DatasetTables,
    ids: dict[int, str],
    splits: list[tuple[set[str], str, set[int]]],
) -> pa.Table:
    return pa.Table.from_pylist(
        [
            {
                "_episode_id": ids[episode.episode_index],
                "recording_episode_id": episode.recording_episode_id,
                "domain": dataset.domain,
                "source": source_name,
                "dataset": dataset.name.rsplit("/", 1)[-1],
                "episode_index": episode.episode_index,
                "task": episode.task,
                "task_family": task_family(
                    episode.task,
                    experiment.labels.task_family_choices,
                ),
                "variant": variant(dataset.name, experiment.labels.variant_pattern),
                "length_frames": episode.length_frames,
                "duration_s": episode.length_frames / episode.fps,
                "fps": episode.fps,
                "split": next(
                    (
                        split
                        for domains, split, indices in splits
                        if dataset.domain in domains
                        and episode.episode_index in indices
                    ),
                    episode.split or "train",
                ),
                "platform": experiment.platform.name,
                "platform_category": experiment.platform.category,
                "format": source_format,
                "source_version": source_version,
                "attributes": json.dumps(episode.attributes),
            }
            for episode in tables.episodes
        ],
    )


DatasetTask = tuple[str, int, DatasetFolder]


def read_dataset_folder(task: DatasetTask) -> dict[str, pa.Table]:
    """Read one dataset folder's recording sessions into episodes, frames and video_refs; runs as a Ray task."""
    experiment_id, position, dataset = task
    experiment = get_experiment(experiment_id)
    source = experiment.sources[position]
    filesystem, store_root = store.filesystem()
    root = source_root(store_root, source.fetch)
    splits = read_splits(filesystem, root, experiment, position)
    tables = recording.read_dataset(experiment, source, dataset)
    ids = {
        episode.episode_index: episode_id(
            experiment.id,
            dataset,
            episode.episode_index,
        )
        for episode in tables.episodes
    }
    episodes = episode_rows(
        experiment,
        source.name,
        source.format,
        source.fetch.folder,
        dataset,
        tables,
        ids,
        splits,
    )
    frames = tables.frames
    frame_ids = [ids[int(i)] for i in frames["episode_index"].to_numpy()]
    frames = frames.drop_columns(["episode_index"])
    frames = frames.add_column(
        0,
        "_episode_id",
        pa.array(frame_ids, pa.string()),
    )
    frames = frames.add_column(
        1,
        "domain",
        pa.array([dataset.domain] * len(frames), pa.string()),
    )
    video_refs = pa.Table.from_pylist(
        [
            {
                "_episode_id": ids[video.episode_index],
                "domain": dataset.domain,
                "camera": video.camera,
                # The clips are in recording.video_segments under this episode and camera
                "recording_episode_id": video.recording_episode_id,
                "recording_camera": video.recording_camera,
                # The video's span in t_s
                "start_s": video.start_s,
                "end_s": video.end_s,
                "frames": video.frames,
                "codec": video.codec,
                "width": video.width,
                "height": video.height,
                "fps": video.fps,
            }
            for video in tables.videos
        ],
    )
    return {"episodes": episodes, "frames": frames, "video_refs": video_refs}


def read_experiment_sources(experiment: Experiment) -> dict[str, pa.Table]:
    """Read every dataset folder of every source from the Recording layer, in parallel."""
    tasks: list[DatasetTask] = [
        (experiment.id, position, dataset)
        for position, _, dataset in recording.dataset_folders(experiment)
    ]
    parts: dict[str, list[pa.Table]] = defaultdict(list)
    for result in parallel_map(read_dataset_folder, tasks):
        for name, table in result.items():
            parts[name].append(table)
    tables = {
        name: pa.concat_tables(parts[name], promote_options="permissive")
        for name in ("episodes", "frames", "video_refs")
    }
    episode_ids = tables["episodes"]["_episode_id"].to_pylist()
    if len(episode_ids) != len(set(episode_ids)):
        message = (
            f"{experiment.id}: episode ids repeat; give dataset folders distinct names"
        )
        raise ValueError(message)
    tables["experiments"] = experiment_row(experiment)
    tables["signal_dictionary"] = experiment.signal_dictionary()
    return tables


@dg.multi_asset(
    specs=[
        dg.AssetSpec(
            ["canonical", name],
            deps=[raw_files, *(["recording", table] for table in recording.TABLES)],
            group_name="canonical",
            code_version=CANONICAL_CODE_VERSION,
        )
        for name in CANONICAL_TABLES
    ],
    partitions_def=experiment_partitions,
)
def canonical_tables(
    context: dg.AssetExecutionContext,
    compute: JobRunner,
) -> Iterator[dg.MaterializeResult]:
    """Read the experiment's recording sessions into the shared Canonical tables, as a Ray job (jobs/canonical.py)."""
    invocation = compute.run(
        context,
        "jobs.canonical",
        {"experiment_id": context.partition_key},
    )
    yield from invocation.get_results()


def write_canonical_tables(experiment: Experiment) -> dict[str, dict[str, str | int]]:
    """Read the experiment's sources and replace its rows in every Canonical table."""
    tables = read_experiment_sources(experiment)
    written = {}
    for name in CANONICAL_TABLES:
        table = tables[name]
        if "_experiment_id" not in table.column_names:
            table = with_experiment(table, experiment.id)
        dataset = store.replace_experiment("canonical", name, table, experiment.id)
        written[name] = table_metadata(dataset, experiment.id)
    return written


@dg.asset_check(asset=dg.AssetKey(["canonical", "frames"]))
def frames_time_increases() -> dg.AssetCheckResult:
    frames = store.open_table("canonical", "frames").to_table(
        columns=["_episode_id", "frame_index", "t_s"],
    )
    bad = [
        episode
        for episode, table in frames_by_episode(frames).items()
        if np.any(np.diff(table["t_s"].to_numpy()) <= 0)
    ]
    return dg.AssetCheckResult(
        passed=not bad,
        metadata={"episodes_with_non_increasing_time": dg.MetadataValue.json(bad[:20])},
    )


@dg.asset_check(asset=dg.AssetKey(["canonical", "video_refs"]))
def every_episode_has_all_cameras() -> dg.AssetCheckResult:
    episodes = store.read_table("canonical", "episodes").select(
        ["_experiment_id", "_episode_id"],
    )
    cameras: dict[str, set[str]] = defaultdict(set)
    for row in store.read_table("canonical", "video_refs").to_pylist():
        cameras[row["_episode_id"]].add(row["camera"])
    configs = load_experiments()
    missing = sorted(
        row["_episode_id"]
        for row in episodes.to_pylist()
        if row["_experiment_id"] in configs
        and cameras[row["_episode_id"]]
        != {camera.name for camera in configs[row["_experiment_id"]].cameras}
    )
    return dg.AssetCheckResult(
        passed=not missing,
        metadata={"episodes_missing_a_camera": dg.MetadataValue.json(missing[:20])},
    )


# Derived

PHASES_CODE_VERSION = "3"
PHASES_SCHEMA = pa.schema(
    [
        ("_experiment_id", pa.string()),
        ("_episode_id", pa.string()),
        ("domain", pa.string()),
        ("phase_index", pa.int64()),
        ("phase", pa.string()),
        ("frame_start", pa.int64()),
        ("frame_end", pa.int64()),
        ("t0_s", pa.float64()),
        ("t1_s", pa.float64()),
        ("duration_s", pa.float64()),
        ("uri", pa.string()),
    ],
)
EVENTS_SCHEMA = pa.schema(
    [
        ("_experiment_id", pa.string()),
        ("_episode_id", pa.string()),
        ("domain", pa.string()),
        ("event", pa.string()),
        ("frame_index", pa.int64()),
        ("t_s", pa.float64()),
        ("value", pa.float64()),
        ("description", pa.string()),
    ],
)


def segment_experiment(experiment: Experiment) -> tuple[list[dict], list[dict]]:
    frames = store.read_experiment("canonical", "frames", experiment.id)
    segment = segmenter(experiment.segmentation.method)
    phase_rows: list[dict] = []
    event_rows: list[dict] = []
    for episode, table in frames_by_episode(frames).items():
        t_s = table["t_s"].to_numpy()
        frame_index = table["frame_index"].to_numpy()
        domain = table["domain"][0].as_py()
        phases, events = segment(table, experiment.segmentation.params)
        frame_period = float(np.median(np.diff(t_s))) if len(t_s) > 1 else 0.0
        for position, phase in enumerate(phases):
            t0 = float(t_s[phase.start])
            t1 = float(t_s[phase.end - 1]) + frame_period
            phase_rows.append(
                {
                    "_experiment_id": experiment.id,
                    "_episode_id": episode,
                    "domain": domain,
                    "phase_index": position,
                    "phase": phase.name,
                    "frame_start": int(frame_index[phase.start]),
                    "frame_end": int(frame_index[phase.end - 1]) + 1,
                    "t0_s": t0,
                    "t1_s": t1,
                    "duration_s": t1 - t0,
                    "uri": f"episode://{episode}@{t0:.2f}-{t1:.2f}",
                },
            )
        event_rows.extend(
            {
                "_experiment_id": experiment.id,
                "_episode_id": episode,
                "domain": domain,
                "event": event.name,
                "frame_index": int(frame_index[event.frame]),
                "t_s": float(t_s[event.frame]),
                "value": event.value,
                "description": event.description,
            }
            for event in events
        )
    return phase_rows, event_rows


@dg.multi_asset(
    specs=[
        dg.AssetSpec(
            ["derived", name],
            deps=[dg.AssetKey(["canonical", "frames"])],
            group_name="derived",
            code_version=PHASES_CODE_VERSION,
        )
        for name in ("phases", "events")
    ],
    partitions_def=experiment_partitions,
)
def derived_phases_and_events(
    context: dg.AssetExecutionContext,
) -> Iterator[dg.MaterializeResult]:
    """Segment every episode into phases, with point events, by the experiment's segmentation method."""
    experiment = get_experiment(context.partition_key)
    phase_rows, event_rows = segment_experiment(experiment)
    for name, table in (
        ("phases", pa.Table.from_pylist(phase_rows, schema=PHASES_SCHEMA)),
        ("events", pa.Table.from_pylist(event_rows, schema=EVENTS_SCHEMA)),
    ):
        dataset = store.replace_experiment(
            "derived",
            name,
            with_producer_version(table, PHASES_CODE_VERSION),
            experiment.id,
        )
        yield dg.MaterializeResult(
            asset_key=["derived", name],
            metadata=table_metadata(dataset, experiment.id),
        )


# Stats: small per-experiment aggregates, so dashboards read these instead of frames

STATS_CODE_VERSION = "2"
PHASE_STATS_SCHEMA = pa.schema(
    [
        ("_experiment_id", pa.string()),
        ("domain", pa.string()),
        ("phase", pa.string()),
        ("usual_index", pa.int64()),
        ("episodes", pa.int64()),
        ("mean_s", pa.float64()),
        ("p50_s", pa.float64()),
        ("p90_s", pa.float64()),
        ("min_s", pa.float64()),
        ("max_s", pa.float64()),
    ],
)
SIGNAL_STATS_SCHEMA = pa.schema(
    [
        ("_experiment_id", pa.string()),
        ("domain", pa.string()),
        ("phase", pa.string()),
        ("signal", pa.string()),
        ("frames", pa.int64()),
        ("mean", pa.float64()),
        ("std", pa.float64()),
        ("min", pa.float64()),
        ("max", pa.float64()),
    ],
)


def phase_stats(experiment_id: str, phases: list[dict]) -> pa.Table:
    """Phase durations per domain and phase."""
    durations: dict[tuple[str, str], list[float]] = defaultdict(list)
    indexes: dict[tuple[str, str], list[int]] = defaultdict(list)
    for phase in phases:
        key = (phase["domain"], phase["phase"])
        durations[key].append(phase["t1_s"] - phase["t0_s"])
        indexes[key].append(phase["phase_index"])
    rows = []
    for (domain, name), values in sorted(durations.items()):
        array = np.array(values)
        rows.append(
            {
                "_experiment_id": experiment_id,
                "domain": domain,
                "phase": name,
                "usual_index": int(np.median(indexes[(domain, name)])),
                "episodes": len(array),
                "mean_s": float(array.mean()),
                "p50_s": float(np.percentile(array, 50)),
                "p90_s": float(np.percentile(array, 90)),
                "min_s": float(array.min()),
                "max_s": float(array.max()),
            },
        )
    return pa.Table.from_pylist(rows, schema=PHASE_STATS_SCHEMA)


def signal_stats(
    experiment: Experiment,
    frames: pa.Table,
    phases: list[dict],
) -> pa.Table:
    """Each signal's distribution per domain and phase, over the frames inside each phase."""
    by_episode: dict[str, list[dict]] = defaultdict(list)
    for phase in phases:
        by_episode[phase["_episode_id"]].append(phase)
    values: dict[tuple[str, str, str], list[np.ndarray]] = defaultdict(list)
    for episode, episode_frames in frames_by_episode(frames).items():
        episode_phases = sorted(by_episode.get(episode, []), key=lambda p: p["t0_s"])
        if not episode_phases:
            continue
        times = episode_frames["t_s"].to_numpy()
        starts = np.array([phase["t0_s"] for phase in episode_phases])
        ends = np.array([phase["t1_s"] for phase in episode_phases])
        # The last phase that starts at or before each frame, if the frame is inside it
        which = np.searchsorted(starts, times, side="right") - 1
        inside = (which >= 0) & (times <= ends[np.clip(which, 0, None)])
        for signal in experiment.columns():
            column = episode_frames[signal].to_numpy(zero_copy_only=False)
            column = column.astype(np.float64)
            for position, phase in enumerate(episode_phases):
                selected = column[inside & (which == position)]
                selected = selected[~np.isnan(selected)]
                if len(selected):
                    values[(phase["domain"], phase["phase"], signal)].append(selected)
    rows = []
    for (domain, name, signal), chunks in sorted(values.items()):
        array = np.concatenate(chunks)
        rows.append(
            {
                "_experiment_id": experiment.id,
                "domain": domain,
                "phase": name,
                "signal": signal,
                "frames": len(array),
                "mean": float(array.mean()),
                "std": float(array.std()),
                "min": float(array.min()),
                "max": float(array.max()),
            },
        )
    return pa.Table.from_pylist(rows, schema=SIGNAL_STATS_SCHEMA)


@dg.multi_asset(
    specs=[
        dg.AssetSpec(
            ["derived", name],
            deps=[
                dg.AssetKey(["derived", "phases"]),
                dg.AssetKey(["canonical", "frames"]),
            ],
            group_name="derived",
            code_version=STATS_CODE_VERSION,
        )
        for name in ("phase_stats", "signal_stats")
    ],
    partitions_def=experiment_partitions,
)
def derived_stats(context: dg.AssetExecutionContext) -> Iterator[dg.MaterializeResult]:
    """Phase durations and signal distributions per domain and phase, for dashboards."""
    experiment = get_experiment(context.partition_key)
    phases = store.read_experiment("derived", "phases", experiment.id).to_pylist()
    frames = store.open_table("canonical", "frames").to_table(
        columns=["_episode_id", "frame_index", "t_s", *experiment.columns()],
        filter=f"_experiment_id = '{experiment.id}'",
    )
    for name, table in (
        ("phase_stats", phase_stats(experiment.id, phases)),
        ("signal_stats", signal_stats(experiment, frames, phases)),
    ):
        dataset = store.replace_experiment(
            "derived",
            name,
            with_producer_version(table, STATS_CODE_VERSION),
            experiment.id,
        )
        yield dg.MaterializeResult(
            asset_key=["derived", name],
            metadata=table_metadata(dataset, experiment.id),
        )


@dg.asset_check(asset=dg.AssetKey(["derived", "phases"]))
def phases_cover_episodes() -> dg.AssetCheckResult:
    phases = store.read_table("derived", "phases").to_pylist()
    by_episode: dict[str, list[dict]] = defaultdict(list)
    for row in phases:
        by_episode[row["_episode_id"]].append(row)
    gaps = []
    unsegmented = []
    for episode, rows in by_episode.items():
        rows.sort(key=lambda row: row["phase_index"])
        if any(a["frame_end"] != b["frame_start"] for a, b in itertools.pairwise(rows)):
            gaps.append(episode)
        if rows[0]["phase"] == "unsegmented":
            unsegmented.append(episode)
    unsegmented_share = len(unsegmented) / max(1, len(by_episode))
    return dg.AssetCheckResult(
        passed=not gaps and unsegmented_share < 0.1,
        metadata={
            "episodes_with_gaps": dg.MetadataValue.json(gaps[:20]),
            "unsegmented_episodes": dg.MetadataValue.json(unsegmented[:20]),
            "unsegmented_share": dg.MetadataValue.float(unsegmented_share),
        },
    )


PAIRS_CODE_VERSION = "3"


def pair_rows(experiment: Experiment) -> list[dict]:
    signals = experiment.pairing.signals
    episodes = store.read_experiment("canonical", "episodes", experiment.id).to_pylist()
    frames = store.open_table("canonical", "frames").to_table(
        columns=["_episode_id", "frame_index", "t_s", *signals],
        filter=f"_experiment_id = '{experiment.id}'",
    )
    trajectories = {
        episode: pairing.resample(
            table["t_s"].to_numpy(),
            np.stack([table[c].to_numpy() for c in signals], axis=1),
        )
        for episode, table in frames_by_episode(frames).items()
    }
    durations = {row["_episode_id"]: row["duration_s"] for row in episodes}
    group_by = experiment.pairing.group_by
    groups: dict[str, list[dict]] = defaultdict(list)
    for row in episodes:
        groups[str(row[group_by]) if group_by else "all"].append(row)
    rows = []
    for group, members in sorted(groups.items()):
        real = [r["_episode_id"] for r in members if r["domain"] == "real"]
        sim = [r["_episode_id"] for r in members if r["domain"] == "sim"]
        if not real or not sim:
            continue
        distances = pairing.trajectory_rmse(
            np.stack([trajectories[e] for e in real]),
            np.stack([trajectories[e] for e in sim]),
        )
        for row, column, rank, distance in pairing.nearest(
            distances,
            experiment.pairing.per_real_episode,
        ):
            rows.append(
                {
                    "_experiment_id": experiment.id,
                    "real_episode_id": real[row],
                    "sim_episode_id": sim[column],
                    "group": group,
                    "rank": rank,
                    "trajectory_rmse": distance,
                    "duration_ratio": durations[sim[column]] / durations[real[row]],
                    "method": f"trajectory_rms_{pairing.RESAMPLE_POINTS}({','.join(signals)})",
                },
            )
    return rows


@dg.asset(
    key=["derived", "pairs"],
    deps=[dg.AssetKey(["canonical", "episodes"]), dg.AssetKey(["canonical", "frames"])],
    group_name="derived",
    partitions_def=experiment_partitions,
    code_version=PAIRS_CODE_VERSION,
)
def derived_pairs(context: dg.AssetExecutionContext) -> dg.MaterializeResult:
    """Pair each real episode with its closest sim episodes in the same group, by the pairing signals."""
    experiment = get_experiment(context.partition_key)
    table = with_producer_version(
        pa.Table.from_pylist(pair_rows(experiment)),
        PAIRS_CODE_VERSION,
    )
    dataset = store.replace_experiment("derived", "pairs", table, experiment.id)
    return dg.MaterializeResult(metadata=table_metadata(dataset, experiment.id))


EMBEDDINGS_CODE_VERSION = "5"
EMBEDDING_ROW_SCHEMA = pa.schema(
    [
        ("_experiment_id", pa.string()),
        ("_episode_id", pa.string()),
        ("domain", pa.string()),
        ("phase_index", pa.int64()),
        ("phase", pa.string()),
        ("camera", pa.string()),
        ("t_s", pa.float64()),
        ("model", pa.string()),
    ],
)
MODEL_NAME = "dinov2-small"
MODEL_REVISION_SHORT = "8b1f705"


def embeddings_skip_reason(experiment: Experiment) -> str | None:
    if not experiment.video_embeddings:
        return "video_embeddings is off in the experiment config"
    episodes = store.read_experiment("canonical", "episodes", experiment.id)
    domains = sorted(set(episodes["domain"].to_pylist()))
    if len(domains) < 2:
        return f"only {domains[0] if domains else 'no'} episodes, so nothing to compare"
    return None


@dg.asset(
    key=["derived", "phase_embeddings"],
    deps=[
        dg.AssetKey(["canonical", "episodes"]),
        dg.AssetKey(["derived", "phases"]),
        dg.AssetKey(["canonical", "video_refs"]),
    ],
    group_name="derived",
    partitions_def=experiment_partitions,
    code_version=EMBEDDINGS_CODE_VERSION,
)
def derived_phase_embeddings(
    context: dg.AssetExecutionContext,
    compute: JobRunner,
) -> dg.MaterializeResult:
    """Embed the middle frame of every phase, per camera, with DINOv2-small, as a Ray job (jobs/embeddings.py)."""
    experiment = get_experiment(context.partition_key)
    reason = embeddings_skip_reason(experiment)
    if reason is not None:
        context.log.info(f"Skipping video embeddings: {reason}")
        metadata = replace_phase_embeddings(experiment, [])
        return dg.MaterializeResult(metadata={**metadata, "skipped": reason})
    invocation = compute.run(
        context,
        "jobs.embeddings",
        {"experiment_id": context.partition_key},
    )
    return invocation.get_materialize_result()


# A camera of a recording episode, and per keyframe: the phase, the camera name, and the
# keyframe's time in the episode
KeyframeTask = tuple[tuple[str, str], list[tuple[dict, str, int]]]


@cache
def embedder() -> Embedder:
    """Load the model once per process, so a Ray worker reuses it across tasks."""
    return Embedder(threads=available_cpus())


def embed_video(task: KeyframeTask) -> list[dict]:
    """Decode one episode camera's keyframes from its Recording clips and embed them; runs as a Ray task."""
    (recording_episode_id, recording_camera), keyframes = task
    images = recording.decode_frames_at(
        recording_episode_id,
        recording_camera,
        [time_ns for _, _, time_ns in keyframes],
    )
    keyframes = [keyframe for keyframe in keyframes if keyframe[2] in images]
    vectors = embedder().embed([images[time_ns] for _, _, time_ns in keyframes])
    return [
        {
            "_experiment_id": phase["_experiment_id"],
            "_episode_id": phase["_episode_id"],
            "domain": phase["domain"],
            "phase_index": phase["phase_index"],
            "phase": phase["phase"],
            "camera": camera,
            "t_s": (phase["t0_s"] + phase["t1_s"]) / 2,
            "model": f"{MODEL_NAME}@{MODEL_REVISION_SHORT}",
            "embedding": vector,
        }
        for (phase, camera, _), vector in zip(keyframes, vectors, strict=True)
    ]


def write_phase_embeddings(experiment: Experiment) -> dict[str, str | int]:
    """Embed every phase keyframe of the experiment, one task per episode camera, and replace its rows."""
    phases = store.read_experiment("derived", "phases", experiment.id).to_pylist()
    references = store.read_experiment(
        "canonical",
        "video_refs",
        experiment.id,
    ).to_pylist()
    reference_by_key = {(r["_episode_id"], r["camera"]): r for r in references}

    # Group the keyframes by episode camera so each one's clips are read once
    wanted: dict[tuple[str, str], list[tuple[dict, str, int]]] = defaultdict(list)
    for phase in phases:
        middle_s = (phase["t0_s"] + phase["t1_s"]) / 2
        for camera in experiment.cameras:
            reference = reference_by_key.get((phase["_episode_id"], camera.name))
            if reference is not None:
                wanted[
                    (reference["recording_episode_id"], reference["recording_camera"])
                ].append((phase, camera.name, round(middle_s * 1e9)))

    rows = list(
        itertools.chain.from_iterable(
            parallel_map(embed_video, sorted(wanted.items())),
        ),
    )
    return replace_phase_embeddings(experiment, rows)


def replace_phase_embeddings(
    experiment: Experiment,
    rows: list[dict],
) -> dict[str, str | int]:
    embeddings = (
        np.stack([row.pop("embedding") for row in rows]).astype(np.float32)
        if rows
        else np.zeros((0, EMBEDDING_DIMENSION), dtype=np.float32)
    )
    table = pa.Table.from_pylist(rows, schema=EMBEDDING_ROW_SCHEMA).append_column(
        "embedding",
        pa.FixedSizeListArray.from_arrays(
            pa.array(embeddings.ravel()),
            EMBEDDING_DIMENSION,
        ),
    )
    table = with_producer_version(table, EMBEDDINGS_CODE_VERSION)
    dataset = store.replace_experiment(
        "derived",
        "phase_embeddings",
        table,
        experiment.id,
    )
    return table_metadata(dataset, experiment.id)


CARDS_CODE_VERSION = "6"


def describe_episode(
    experiment: Experiment,
    episode: dict,
    phases: list[dict],
    events: list[dict],
) -> str:
    phase_text = ", ".join(
        f"{p['phase']} {p['t0_s']:.1f}-{p['t1_s']:.1f} s" for p in phases
    )
    event_text = "".join(
        f" {e['description']} ({e['event']}, {e['value']:.1f}) at {e['t_s']:.1f} s."
        for e in events
    )
    source = "simulated" if episode["domain"] == "sim" else "real"
    variant_text = f" ({episode['variant']})" if episode["variant"] else ""
    platform = experiment.platform
    return (
        f"{platform.name} {platform.category.replace('_', ' ')} {source} episode "
        f"{episode['episode_index']} "
        f"of {episode['dataset']} in experiment {experiment.name}: "
        f"{episode['task']}{variant_text}, task family {episode['task_family']}, "
        f"{episode['split']} split. "
        f"{episode['length_frames']} frames, {episode['duration_s']:.1f} s. "
        f"Phases: {phase_text}.{event_text}"
    )


def mean_embeddings(experiment_id: str) -> dict[str, list[np.ndarray]]:
    table = store.read_experiment("derived", "phase_embeddings", experiment_id)
    vectors: dict[str, list[np.ndarray]] = defaultdict(list)
    if len(table) == 0:
        return vectors
    matrix = table["embedding"].combine_chunks().flatten().to_numpy()
    matrix = matrix.reshape(-1, EMBEDDING_DIMENSION)
    for episode, vector in zip(table["_episode_id"].to_pylist(), matrix, strict=True):
        vectors[episode].append(vector)
    return vectors


@dg.asset(
    key=["derived", "episode_cards"],
    deps=[
        dg.AssetKey(["canonical", "episodes"]),
        dg.AssetKey(["derived", "phases"]),
        dg.AssetKey(["derived", "events"]),
        dg.AssetKey(["derived", "phase_embeddings"]),
    ],
    group_name="derived",
    partitions_def=experiment_partitions,
    code_version=CARDS_CODE_VERSION,
)
def derived_episode_cards(context: dg.AssetExecutionContext) -> dg.MaterializeResult:
    """One searchable row per episode: a text description (full-text index) and a mean embedding."""
    experiment = get_experiment(context.partition_key)
    episodes = store.read_experiment("canonical", "episodes", experiment.id).to_pylist()
    phases: dict[str, list[dict]] = defaultdict(list)
    for row in store.read_experiment("derived", "phases", experiment.id).to_pylist():
        phases[row["_episode_id"]].append(row)
    events: dict[str, list[dict]] = defaultdict(list)
    for row in store.read_experiment("derived", "events", experiment.id).to_pylist():
        events[row["_episode_id"]].append(row)
    vectors = mean_embeddings(experiment.id)

    descriptions = []
    card_vectors = []
    for episode in episodes:
        ordered = sorted(phases[episode["_episode_id"]], key=lambda p: p["phase_index"])
        descriptions.append(
            describe_episode(
                experiment,
                episode,
                ordered,
                events[episode["_episode_id"]],
            ),
        )
        stacked = vectors.get(episode["_episode_id"])
        # Null when the episode has no embeddings; vector search skips null rows
        card_vectors.append(
            normalize(np.mean(stacked, axis=0)).tolist() if stacked else None,
        )
    table = pa.table(
        {
            "_experiment_id": [experiment.id] * len(episodes),
            "_episode_id": [e["_episode_id"] for e in episodes],
            "domain": [e["domain"] for e in episodes],
            "task_family": [e["task_family"] for e in episodes],
            "split": [e["split"] for e in episodes],
            "description": descriptions,
            "embedding": pa.array(
                card_vectors,
                type=pa.list_(pa.float32(), EMBEDDING_DIMENSION),
            ),
        },
    )
    dataset = store.replace_experiment(
        "derived",
        "episode_cards",
        with_producer_version(table, CARDS_CODE_VERSION),
        experiment.id,
    )
    # Rebuilt over all experiments, so new rows are indexed too
    dataset.create_scalar_index("description", index_type="INVERTED", replace=True)
    return dg.MaterializeResult(metadata=table_metadata(dataset, experiment.id))


FINDINGS_SCHEMA = pa.schema(
    [
        ("finding_id", pa.string()),
        ("created_at", pa.timestamp("us", tz="UTC")),
        ("author", pa.string()),
        ("_experiment_id", pa.string()),
        ("real_episode_id", pa.string()),
        ("sim_episode_id", pa.string()),
        ("phase", pa.string()),
        ("signal", pa.string()),
        ("severity", pa.string()),
        ("title", pa.string()),
        ("body", pa.string()),
        ("evidence_uri", pa.string()),
        # JSON {"<layer>/<table>": version} of every table when the finding was saved;
        # store-maintenance tags these versions so they stay readable
        ("table_versions", pa.string()),
    ],
)


@dg.asset(key=["derived", "findings"], group_name="derived", code_version="4")
def derived_findings() -> dg.MaterializeResult:
    """Create the findings table agents append to, shared by all experiments; existing findings are kept."""
    try:
        dataset = store.open_table("derived", "findings")
        missing = [f for f in FINDINGS_SCHEMA if f.name not in dataset.schema.names]
        if missing:
            dataset.add_columns(missing)
            dataset = store.open_table("derived", "findings")
    except (FileNotFoundError, ValueError, OSError):
        dataset = store.write_table(
            "derived",
            "findings",
            FINDINGS_SCHEMA.empty_table(),
        )
    return dg.MaterializeResult(
        metadata={
            "uri": dg.MetadataValue.text(dataset.uri),
            "rows": dg.MetadataValue.int(dataset.count_rows()),
        },
    )
