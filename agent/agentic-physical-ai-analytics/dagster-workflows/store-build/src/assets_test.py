import json
from pathlib import Path

import assets
import dagster as dg
import duckdb
import numpy as np
import pyarrow.compute as pc
import pytest
import recording
import store
from compute import JobRunner
from conftest import FPS, TOY_DRONE_ID, TOY_LEROBOT_ID, frame_brightness
from experiments import DEFAULT_EXPERIMENTS_DIR, get_experiment, load_experiment
from fetchers import FETCHERS
from segmentation import METHODS

TABLE_ASSETS = [
    assets.raw_files,
    assets.recording_tables,
    assets.canonical_tables,
    assets.derived_phases_and_events,
    assets.derived_stats,
    assets.derived_pairs,
    assets.derived_findings,
]
# Heavy assets run their job modules as local processes through Dagster Pipes
RESOURCES = {"compute": JobRunner()}
# Holds the experiment partitions, which the metadata/experiments asset adds
INSTANCE = dg.DagsterInstance.ephemeral()
TABLE_SELECTION = [
    "raw/files",
    *(f"recording/{table}" for table in recording.TABLES),
    "canonical/experiments",
    "canonical/episodes",
    "canonical/frames",
    "canonical/video_refs",
    "canonical/signal_dictionary",
    "derived/phases",
    "derived/events",
    "derived/phase_stats",
    "derived/signal_stats",
    "derived/pairs",
]


def materialize(experiment_id: str) -> dg.ExecuteInProcessResult:
    return dg.materialize(
        TABLE_ASSETS,
        selection=TABLE_SELECTION,
        partition_key=experiment_id,
        resources=RESOURCES,
        instance=INSTANCE,
    )


@pytest.fixture(scope="module", autouse=True)
def experiment_partitions() -> None:
    assert dg.materialize([assets.metadata_experiments], instance=INSTANCE).success


class TestExperimentPartitions:
    def test_every_experiment_has_a_partition(self) -> None:
        assert set(INSTANCE.get_dynamic_partitions(assets.EXPERIMENT_PARTITIONS)) == {
            TOY_LEROBOT_ID,
            TOY_DRONE_ID,
        }
        assert assets.new_experiment_ids(INSTANCE) == []


@pytest.mark.usefixtures("experiment_store")
class TestStoreBuild:
    def test_lerobot_experiment(self) -> None:
        assert materialize(TOY_LEROBOT_ID).success

        episodes = store.read_table("canonical", "episodes").to_pylist()
        assert len(episodes) == 7
        holdout = [e["_episode_id"] for e in episodes if e["split"] == "holdout"]
        assert holdout == [f"{TOY_LEROBOT_ID}/real/paraflex-apart/ep_0001"]
        sim = next(e for e in episodes if e["domain"] == "sim")
        assert sim["variant"] == "cube"
        assert sim["task_family"] == "cube"
        assert sim["format"] == "lerobot_v3"

        frames = store.read_table("canonical", "frames")
        assert frames.num_rows == 7 * 240
        assert "cmd_gripper_open_pct" in frames.column_names

        references = store.read_table("canonical", "video_refs").to_pylist()
        assert len(references) == 14
        front = next(
            r
            for r in references
            if r["_episode_id"] == episodes[0]["_episode_id"] and r["camera"] == "front"
        )
        assert front["recording_episode_id"] == episodes[0]["recording_episode_id"]
        assert front["recording_camera"] == "observation.images.front"
        assert front["frames"] == 240
        assert front["codec"] == "av1"

        phases = store.read_table("derived", "phases").to_pylist()
        first = [
            p["phase"] for p in phases if p["_episode_id"] == episodes[0]["_episode_id"]
        ]
        assert first == ["rest", "reach", "grasp", "retract", "settle"]

        pairs = store.read_table("derived", "pairs").to_pylist()
        assert len(pairs) == 3 * 3
        top = next(
            p
            for p in pairs
            if p["real_episode_id"].endswith("ep_0000") and p["rank"] == 1
        )
        # The sim episode with the smallest joint offset is the closest
        assert top["sim_episode_id"] == (
            f"{TOY_LEROBOT_ID}/sim/paraflex_grab_cube_even4_setC_v3/ep_0000"
        )
        # Findings are shared by all experiments, so the table is not partitioned
        assert dg.materialize([assets.derived_findings]).success
        assert store.read_table("derived", "findings").num_rows == 0

    def test_recording_layer_keeps_the_source_and_its_videos(self) -> None:
        assert materialize(TOY_LEROBOT_ID).success
        sessions = store.read_table("recording", "sessions").to_pylist()
        assert len(sessions) == 2
        real = next(
            s for s in sessions if s["_session_id"].endswith("/real/paraflex-apart")
        )
        assert real["_session_id"] == "uploads/toy-lerobot/v1/real/paraflex-apart"
        assert real["_origin"] == "real_world"
        assert real["_source_format"] == "lerobot_v3"
        signals = store.read_table("recording", "signals").to_pylist()
        roles = {(s["signal"], s["_role"]) for s in signals}
        assert ("observation.state", "observation") in roles
        assert ("action", "action") in roles

        # A frame read back from the AV1 clips is the one recorded at that time
        recording_episode_id = f"{real['_session_id']}/000001"
        time_ns = round(30 / FPS * 1e9)
        images = recording.decode_frames_at(
            recording_episode_id,
            "observation.images.front",
            [time_ns],
        )
        assert abs(np.asarray(images[time_ns]).mean() - frame_brightness(1, 30)) < 6

        # Converting again skips the sessions already there
        assert materialize(TOY_LEROBOT_ID).success
        assert store.read_table("recording", "sessions").num_rows == 2

    def test_drone_experiment(self) -> None:
        # Another platform category: no cameras, no gripper, threshold phases
        assert materialize(TOY_DRONE_ID).success
        episodes = store.read_table("canonical", "episodes").to_pylist()
        assert {e["platform_category"] for e in episodes} == {"drone"}
        assert {e["task"] for e in episodes} == {"Hover at 2 m and land"}
        assert len(store.read_table("canonical", "video_refs")) == 0

        phases = store.read_table("derived", "phases").to_pylist()
        first = [
            p["phase"]
            for p in sorted(phases, key=lambda p: p["phase_index"])
            if p["_episode_id"] == f"{TOY_DRONE_ID}/real/field/ep_0000"
        ]
        assert first == ["ground", "airborne", "ground"]
        events = store.read_table("derived", "events").to_pylist()
        assert {e["event"] for e in events} == {"airborne_start", "ground_start"}
        assert len(store.read_table("derived", "pairs")) == 2 * 3

        # Dashboards read small aggregates instead of frames
        stats = store.read_table("derived", "phase_stats").to_pylist()
        airborne = next(
            s for s in stats if s["domain"] == "real" and s["phase"] == "airborne"
        )
        assert airborne["episodes"] == 2
        assert 0 < airborne["p50_s"] <= airborne["p90_s"] <= airborne["max_s"]
        signals = store.read_table("derived", "signal_stats").to_pylist()
        assert {(s["phase"], s["signal"]) for s in signals} >= {
            ("airborne", "altitude_m"),
            ("ground", "thrust_pct"),
        }
        ground = next(
            s
            for s in signals
            if (s["domain"], s["phase"], s["signal"])
            == ("real", "ground", "altitude_m")
        )
        assert ground["max"] <= 0.5

        # Lookup columns are indexed as tables are written
        indexes = {
            index.name
            for index in store.open_table("derived", "pairs").describe_indices()
        }
        assert {
            "_experiment_id_idx",
            "real_episode_id_idx",
            "sim_episode_id_idx",
        } <= indexes

        dictionary = store.read_table("canonical", "signal_dictionary").to_pylist()
        assert {(r["column"], r["quantity"]) for r in dictionary} == {
            ("altitude_m", "position"),
            ("cmd_altitude_m", "position"),
            ("thrust_pct", "actuator"),
        }

    def test_video_embeddings_skip_when_off_or_one_sided(self) -> None:
        assert materialize(TOY_LEROBOT_ID).success
        experiment = get_experiment(TOY_LEROBOT_ID)
        assert assets.embeddings_skip_reason(experiment) is None
        off = experiment.model_copy(update={"video_embeddings": False})
        assert assets.embeddings_skip_reason(off) == (
            "video_embeddings is off in the experiment config"
        )
        # Keep only the real episodes
        episodes = store.read_experiment("canonical", "episodes", TOY_LEROBOT_ID)
        real = episodes.filter(pc.equal(episodes["domain"], "real"))
        store.replace_experiment("canonical", "episodes", real, TOY_LEROBOT_ID)
        assert assets.embeddings_skip_reason(experiment) == (
            "only real episodes, so nothing to compare"
        )

    def test_experiments_share_tables_without_touching_each_other(self) -> None:
        assert materialize(TOY_LEROBOT_ID).success
        assert materialize(TOY_DRONE_ID).success
        # Rerunning one experiment replaces only its own rows
        assert materialize(TOY_DRONE_ID).success

        episodes = store.read_table("canonical", "episodes")
        counts = {
            experiment: episodes["_experiment_id"].to_pylist().count(experiment)
            for experiment in (TOY_LEROBOT_ID, TOY_DRONE_ID)
        }
        assert counts == {TOY_LEROBOT_ID: 7, TOY_DRONE_ID: 5}

        # One frames table holds both platforms; a signal is null where a platform lacks it
        connection = duckdb.connect()
        connection.execute("INSTALL lance; LOAD lance")
        frames_uri = store.table_uri("canonical", "frames")
        sql = (
            "SELECT _experiment_id, count(altitude_m), count(shoulder_lift_deg) "  # noqa: S608
            f"FROM '{frames_uri}' GROUP BY ALL ORDER BY ALL"
        )
        assert sorted(connection.execute(sql).fetchall()) == sorted(
            [(TOY_DRONE_ID, 5 * 150, 0), (TOY_LEROBOT_ID, 0, 7 * 240)],
        )
        experiments = store.read_table("canonical", "experiments").to_pylist()
        assert {e["_experiment_id"]: e["name"] for e in experiments} == {
            TOY_DRONE_ID: "toy-drone",
            TOY_LEROBOT_ID: "toy-lerobot",
        }
        dictionary = store.read_table("canonical", "signal_dictionary").to_pylist()
        assert {(d["_experiment_id"], d["column"]) for d in dictionary} >= {
            (TOY_DRONE_ID, "altitude_m"),
            (TOY_LEROBOT_ID, "cmd_gripper_open_pct"),
        }

    def test_checks_pass(self) -> None:
        materialize(TOY_LEROBOT_ID)
        result = dg.materialize(
            [
                *TABLE_ASSETS,
                assets.frames_time_increases,
                assets.every_episode_has_all_cameras,
                assets.phases_cover_episodes,
            ],
            selection=TABLE_SELECTION,
            partition_key=TOY_DRONE_ID,
            resources=RESOURCES,
            instance=INSTANCE,
        )
        checks = result.get_asset_check_evaluations()
        assert len(checks) == 3
        assert all(check.passed for check in checks)


class TestDescribeEpisode:
    def test_description_mentions_experiment_task_and_phases(self) -> None:
        text = assets.describe_episode(
            get_experiment(TOY_LEROBOT_ID),
            {
                "domain": "sim",
                "episode_index": 3,
                "dataset": "paraflex_grab_cube_even100_setC_v3",
                "task": "Grab the cube",
                "variant": "cube",
                "task_family": "cube",
                "split": "train",
                "length_frames": 240,
                "duration_s": 8.0,
            },
            [{"phase": "reach", "t0_s": 0.5, "t1_s": 3.0}],
            [
                {
                    "event": "grip_hold",
                    "value": 5.4,
                    "t_s": 4.0,
                    "description": "Gripper holds wider",
                },
            ],
        )
        assert "toy_arm arm simulated episode 3" in text
        assert "experiment toy-lerobot" in text
        assert "reach 0.5-3.0 s" in text
        assert "grip_hold, 5.4" in text


class TestRealExperimentConfigs:
    def test_every_config_loads_and_names_known_plugins(self) -> None:
        paths = sorted(Path(DEFAULT_EXPERIMENTS_DIR).glob("*.yaml"))
        assert paths
        for path in paths:
            experiment = load_experiment(path)
            assert experiment.segmentation.method in METHODS
            for source in experiment.sources:
                assert source.format in recording.FORMATS
                assert source.fetch.kind in FETCHERS


@pytest.mark.usefixtures("experiment_store")
class TestRawKeys:
    def test_experiments_list_the_raw_data_the_raw_index_records(self) -> None:
        # Store upkeep (store-maintenance) tells unused raw data by comparing these two
        assert materialize(TOY_DRONE_ID).success
        experiments = store.read_table("canonical", "experiments").to_pylist()
        raw_keys = {e["_experiment_id"]: e["raw_keys"] for e in experiments}
        filesystem, _ = store.filesystem()
        drone = get_experiment(TOY_DRONE_ID)
        assert raw_keys == {TOY_DRONE_ID: [s.fetch.raw_key for s in drone.sources]}
        for raw_key in raw_keys[TOY_DRONE_ID]:
            with filesystem.open_input_stream(store.raw_index_path(raw_key)) as stream:
                entry = json.loads(stream.read())
            assert entry == {"raw_key": raw_key, "experiment_id": TOY_DRONE_ID}
