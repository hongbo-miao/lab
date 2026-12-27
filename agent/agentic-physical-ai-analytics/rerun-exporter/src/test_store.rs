//! A small store with two experiments, written straight to Lance tables, for tests.
//!
//! The store build owns how these tables are built; the exporter only reads them, so the tests write
//! the columns it reads and nothing more. The drone has a front camera, kept in the Recording
//! layer as two clips per episode; the car has no cameras.

use std::path::Path;
use std::sync::Arc;

use duckdb::Connection;
use lance::deps::arrow_array::{
    ArrayRef, Int64Array, RecordBatch, RecordBatchIterator, StringArray,
};
use lance::deps::arrow_schema::{DataType, Field, Schema};
use lance::{BlobArrayBuilder, Dataset, blob_field};
use recording_lance_core::SCHEMA_VERSION;
use tempfile::TempDir;

use crate::store::{Store, StoreConfig, literal};
use crate::video::tests::clip;

pub const DRONE_ID: &str = "01a286ac-5d92-7220-ac43-f87e29e9c145";
pub const CAR_ID: &str = "01a286ac-5d92-7220-ac43-f87d930c94f9";
const FPS: u32 = 10;
const FRAMES: u32 = 50;
/// Frames in each of an episode's two clips
const CLIP_FRAMES: [u32; 2] = [30, 20];

/// The Recording layer's session and episode of a canonical episode.
fn recording_episode(domain: &str) -> (String, String) {
    let session = format!("uploads/toy-drone/{domain}");
    (session.clone(), format!("{session}/000000"))
}

pub fn episode_id(experiment_id: &str, domain: &str, index: u32) -> String {
    format!("{experiment_id}/{domain}/field/ep_{index:04}")
}

struct Experiment {
    id: &'static str,
    name: &'static str,
    has_camera: bool,
}

const DRONE: Experiment = Experiment {
    id: DRONE_ID,
    name: "toy-drone",
    has_camera: true,
};
const CAR: Experiment = Experiment {
    id: CAR_ID,
    name: "toy-car",
    has_camera: false,
};

pub struct ToyStore {
    pub folder: TempDir,
    pub store: Store,
    // Keeps the runtime the store waits on alive for the test
    _runtime: Option<tokio::runtime::Runtime>,
}

impl ToyStore {
    pub fn new() -> Self {
        let runtime = tokio::runtime::Runtime::new().unwrap();
        Self::with_handle(runtime.handle().clone(), Some(runtime))
    }

    /// A store on an existing runtime, for tests that run inside one.
    pub fn on_runtime(handle: tokio::runtime::Handle) -> Self {
        Self::with_handle(handle, None)
    }

    fn with_handle(
        handle: tokio::runtime::Handle,
        runtime: Option<tokio::runtime::Runtime>,
    ) -> Self {
        let folder = tempfile::tempdir().unwrap();
        write_recording(folder.path());
        let store = Store::open(StoreConfig::local(folder.path()), handle).unwrap();
        let toy = Self {
            folder,
            store,
            _runtime: runtime,
        };
        toy.write_tables(&[DRONE, CAR], false);
        toy
    }

    /// Rewrite every table, experiments in the other order; with `change_drone_real`, drop the
    /// drone's real episode's first phase.
    pub fn write_all(&self, change_drone_real: bool) {
        self.write_tables(&[CAR, DRONE], change_drone_real);
    }

    fn write_tables(&self, experiments: &[Experiment], change_drone_real: bool) {
        let root = self.folder.path();
        let union = |rows: Vec<String>| rows.join(" UNION ALL ");
        let mut tables: Vec<(&str, &str, Vec<String>)> = vec![
            ("canonical", "experiments", Vec::new()),
            ("canonical", "signal_dictionary", Vec::new()),
            ("canonical", "episodes", Vec::new()),
            ("canonical", "frames", Vec::new()),
            ("canonical", "video_refs", Vec::new()),
            ("derived", "phases", Vec::new()),
            ("derived", "pairs", Vec::new()),
        ];
        for experiment in experiments {
            let id = literal(experiment.id);
            let real = episode_id(experiment.id, "real", 0);
            let sim = episode_id(experiment.id, "sim", 0);
            let cameras = if experiment.has_camera {
                "['front']"
            } else {
                "CAST([] AS VARCHAR[])"
            };
            tables[0].2.push(format!(
                "SELECT {id} AS _experiment_id, {} AS name, {cameras} AS cameras, \
                ['altitude_m'] AS comparison_signals",
                literal(experiment.name)
            ));
            tables[1].2.push(format!(
                "SELECT {id} AS _experiment_id, 'altitude_m' AS \"column\", 'state' AS kind, \
                'position' AS quantity"
            ));
            for (index, (episode, offset, scale)) in [(&real, 0.0, 1.0), (&sim, 0.2, 0.8)]
                .into_iter()
                .enumerate()
            {
                let episode_literal = literal(episode);
                tables[2].2.push(format!(
                    "SELECT {id} AS _experiment_id, {episode_literal} AS _episode_id"
                ));
                tables[3].2.push(format!(
                    "SELECT {id} AS _experiment_id, {episode_literal} AS _episode_id, \
                    CAST(i AS BIGINT) AS frame_index, CAST(i AS DOUBLE) / {FPS} AS t_s, \
                    sin(CAST(i AS DOUBLE) / {FPS}) + {offset} AS altitude_m FROM range({FRAMES}) r(i)"
                ));
                if experiment.has_camera {
                    let (_, recording_episode_id) =
                        recording_episode(if index == 0 { "real" } else { "sim" });
                    tables[4].2.push(format!(
                        "SELECT {id} AS _experiment_id, {episode_literal} AS _episode_id, \
                        'front' AS camera, {} AS recording_episode_id, \
                        'observation.images.front' AS recording_camera",
                        literal(&recording_episode_id),
                    ));
                }
                for (phase_index, (phase, t0_s, t1_s)) in [
                    ("climb", 0.0, 2.0 * scale),
                    ("hover", 2.0 * scale, 4.9 * scale),
                ]
                .into_iter()
                .enumerate()
                {
                    if change_drone_real
                        && experiment.id == DRONE_ID
                        && index == 0
                        && phase_index == 0
                    {
                        continue;
                    }
                    tables[5].2.push(format!(
                        "SELECT {id} AS _experiment_id, {episode_literal} AS _episode_id, \
                        CAST({phase_index} AS BIGINT) AS phase_index, '{phase}' AS phase, \
                        CAST({t0_s} AS DOUBLE) AS t0_s, CAST({t1_s} AS DOUBLE) AS t1_s"
                    ));
                }
            }
            tables[6].2.push(format!(
                "SELECT {id} AS _experiment_id, {} AS real_episode_id, {} AS sim_episode_id, \
                CAST(1 AS BIGINT) AS rank, CAST(0.2 AS DOUBLE) AS trajectory_rmse",
                literal(&real),
                literal(&sim)
            ));
        }
        let connection = Connection::open_in_memory().unwrap();
        connection
            .execute_batch("INSTALL lance; LOAD lance;")
            .unwrap();
        for (layer, name, rows) in tables {
            write_table(&connection, root, layer, name, &union(rows));
        }
    }
}

fn write_table(connection: &Connection, root: &Path, layer: &str, name: &str, select: &str) {
    let path = root.join(layer).join(format!("{name}.lance"));
    if path.exists() {
        std::fs::remove_dir_all(&path).unwrap();
    }
    std::fs::create_dir_all(root.join(layer)).unwrap();
    connection
        .execute_batch(&format!(
            "COPY ({select}) TO {} (FORMAT lance);",
            literal(&path.display().to_string())
        ))
        .unwrap_or_else(|error| panic!("write {layer}/{name}: {error}"));
}

/// Write the drone camera's sessions, clips and frame times to the Recording layer's sessions,
/// video_segments and video_frames, with the lance crate: DuckDB cannot write blob columns.
fn write_recording(root: &Path) {
    let strings = |values: Vec<String>| Arc::new(StringArray::from(values)) as ArrayRef;
    let (mut sessions, mut segments, mut frames) = (Vec::new(), Vec::new(), Vec::new());
    for domain in ["real", "sim"] {
        let (session, episode) = recording_episode(domain);
        sessions.push(session.clone());
        let mut frame_index = 0;
        for (segment_index, count) in CLIP_FRAMES.into_iter().enumerate() {
            let segment_id = format!("{episode}/front/{segment_index:06}");
            segments.push((
                session.clone(),
                episode.clone(),
                segment_id.clone(),
                segment_index as i64,
                clip(count, FPS),
            ));
            for _ in 0..count {
                let time_ns = frame_index * 1_000_000_000 / i64::from(FPS);
                frames.push((episode.clone(), segment_id.clone(), time_ns));
                frame_index += 1;
            }
        }
    }
    let mut clips = BlobArrayBuilder::new(segments.len());
    for segment in &segments {
        clips.push_bytes(&segment.4).unwrap();
    }
    let sessions_batch = RecordBatch::try_new(
        Arc::new(Schema::new(vec![
            Field::new("_session_id", DataType::Utf8, false),
            Field::new("_schema_version", DataType::Utf8, false),
        ])),
        vec![
            strings(sessions.clone()),
            strings(vec![SCHEMA_VERSION.to_string(); sessions.len()]),
        ],
    )
    .unwrap();
    let segments_batch = RecordBatch::try_new(
        Arc::new(Schema::new(vec![
            Field::new("_session_id", DataType::Utf8, false),
            Field::new("_episode_id", DataType::Utf8, false),
            Field::new("camera", DataType::Utf8, false),
            Field::new("_segment_id", DataType::Utf8, false),
            Field::new("_segment_index", DataType::Int64, false),
            blob_field("_clip", false),
        ])),
        vec![
            strings(segments.iter().map(|segment| segment.0.clone()).collect()),
            strings(segments.iter().map(|segment| segment.1.clone()).collect()),
            strings(vec!["observation.images.front".to_string(); segments.len()]),
            strings(segments.iter().map(|segment| segment.2.clone()).collect()),
            Arc::new(Int64Array::from_iter_values(
                segments.iter().map(|segment| segment.3),
            )),
            clips.finish().unwrap(),
        ],
    )
    .unwrap();
    let frames_batch = RecordBatch::try_new(
        Arc::new(Schema::new(vec![
            Field::new("_episode_id", DataType::Utf8, false),
            Field::new("camera", DataType::Utf8, false),
            Field::new("_segment_id", DataType::Utf8, false),
            Field::new("_relative_time_ns", DataType::Int64, false),
        ])),
        vec![
            strings(frames.iter().map(|frame| frame.0.clone()).collect()),
            strings(vec!["observation.images.front".to_string(); frames.len()]),
            strings(frames.iter().map(|frame| frame.1.clone()).collect()),
            Arc::new(Int64Array::from_iter_values(
                frames.iter().map(|frame| frame.2),
            )),
        ],
    )
    .unwrap();
    let folder = root.join("recording");
    // Tests may already run inside a runtime, which cannot block on another future
    std::thread::spawn(move || {
        let runtime = tokio::runtime::Runtime::new().unwrap();
        for (name, batch) in [
            ("sessions", sessions_batch),
            ("video_segments", segments_batch),
            ("video_frames", frames_batch),
        ] {
            let uri = folder.join(format!("{name}.lance")).display().to_string();
            let schema = batch.schema();
            runtime
                .block_on(Dataset::write(
                    RecordBatchIterator::new([Ok(batch)], schema),
                    uri.as_str(),
                    None,
                ))
                .unwrap();
        }
    })
    .join()
    .unwrap();
}
