//! The Recording layer's tables, the single definition both the Python writer and the Rust
//! readers use.
//!
//! Every converter (LeRobot v3, MCAP, RRD) writes exactly these tables with exactly these schemas,
//! so the tables look the same no matter which source format it came from.
//!
//! - `timestamp_ns` is int64 nanoseconds on the source clock, and `sessions.time_reference` says
//!   which: `unix_epoch` (MCAP log or publish time, RRD timestamp timelines) or `episode_start`
//!   (LeRobot, RRD duration timelines). Only `unix_epoch` sessions can be lined up with each other.
//! - `signals.unit` is set only when the source defines it, such as ROS messages under REP 103; a
//!   converter never guesses one.
//! - `episode_id` is `{session_id}/{episode_index:06}`.
//! - Video is stored as GOP-aligned MP4 clips in a Lance blob column, never as per-frame images.
//! - Log lines the robot recorded (ROS `/rosout`, Rerun `TextLog`) go to `logs`, never to
//!   `timeseries`; logs of the services that process recordings do not belong here.
//! - Point clouds (lidar, depth) go to `point_clouds`, one row per cloud with its points packed in
//!   a blob column; recordings without any still get the table, empty.
//!
//! Columns are only added. Renaming or removing one, or changing its type, needs a new major
//! [`SCHEMA_VERSION`], which readers check.

use std::collections::HashMap;
use std::sync::Arc;

use arrow_schema::{DataType, Field, Fields, Schema, TimeUnit};

/// Written to every session row; readers accept sessions with the same major version.
pub const SCHEMA_VERSION: &str = "1.3.0";

pub const SESSIONS: &str = "sessions";
pub const EPISODES: &str = "episodes";
pub const SIGNALS: &str = "signals";
pub const TIMESERIES: &str = "timeseries";
pub const VIDEO_SEGMENTS: &str = "video_segments";
pub const VIDEO_FRAMES: &str = "video_frames";
pub const LOGS: &str = "logs";
pub const POINT_CLOUDS: &str = "point_clouds";
pub const TABLES: [&str; 8] = [
    SESSIONS,
    EPISODES,
    SIGNALS,
    TIMESERIES,
    VIDEO_SEGMENTS,
    VIDEO_FRAMES,
    LOGS,
    POINT_CLOUDS,
];

pub const SOURCE_FORMATS: [&str; 3] = ["lerobot_v3", "mcap", "rrd"];
pub const ORIGINS: [&str; 2] = ["simulation", "real_world"];
pub const TIME_REFERENCES: [&str; 2] = ["unix_epoch", "episode_start"];
/// What the robot sensed and what it was told to do, as LeRobot's observation.* and action keys
pub const SIGNAL_ROLES: [&str; 2] = ["observation", "action"];
/// Severity of a log line, lowest first; converters map their format's levels onto these
pub const LOG_LEVELS: [&str; 6] = ["trace", "debug", "info", "warn", "error", "fatal"];

/// The column holding each video segment's MP4 clip.
pub const CLIP_COLUMN: &str = "clip";
/// The column holding each point cloud's packed points.
pub const POINTS_COLUMN: &str = "points";
/// Lance blob columns, which Lance stores in its own layout rather than as the logical struct.
pub const BLOB_COLUMNS: [&str; 2] = [CLIP_COLUMN, POINTS_COLUMN];
/// Types a point field can have, as ROS sensor_msgs/PointField names them in lower case.
pub const POINT_FIELD_TYPES: [&str; 8] = [
    "int8", "uint8", "int16", "uint16", "int32", "uint32", "float32", "float64",
];
/// Arrow extension name of a Lance blob v2 column.
const BLOB_V2_EXTENSION: &str = "lance.blob.v2";

pub fn episode_id(session_id: &str, episode_index: i64) -> String {
    format!("{session_id}/{episode_index:06}")
}

/// Whether sessions written with `version` can be read by this crate: the same major version.
pub fn is_compatible(version: &str) -> bool {
    let major = |version: &str| version.split('.').next().map(str::to_owned);
    major(version).is_some_and(|found| Some(found) == major(SCHEMA_VERSION))
}

fn required(name: &str, data_type: DataType) -> Field {
    Field::new(name, data_type, false)
}

fn optional(name: &str, data_type: DataType) -> Field {
    Field::new(name, data_type, true)
}

fn list_of(data_type: DataType) -> DataType {
    DataType::List(Arc::new(Field::new_list_field(data_type, true)))
}

/// A Lance blob v2 column, as Python's `lance.blob_field` makes it.
fn blob(name: &str) -> Field {
    let fields = Fields::from(vec![
        optional("data", DataType::LargeBinary),
        optional("uri", DataType::Utf8),
        optional("position", DataType::UInt64),
        optional("size", DataType::UInt64),
    ]);
    required(name, DataType::Struct(fields)).with_metadata(HashMap::from([(
        "ARROW:extension:name".to_string(),
        BLOB_V2_EXTENSION.to_string(),
    )]))
}

pub fn sessions_schema() -> Schema {
    Schema::new(vec![
        required("session_id", DataType::Utf8),
        // One of SOURCE_FORMATS
        required("source_format", DataType::Utf8),
        required("source_uri", DataType::Utf8),
        // One of ORIGINS
        optional("origin", DataType::Utf8),
        optional("platform_id", DataType::Utf8),
        optional("platform_type", DataType::Utf8),
        optional("recording_id", DataType::Utf8),
        optional("frame_rate_hz", DataType::Float64),
        // One of TIME_REFERENCES
        optional("time_reference", DataType::Utf8),
        optional("start_timestamp_ns", DataType::Int64),
        optional("end_timestamp_ns", DataType::Int64),
        required("schema_version", DataType::Utf8),
        required(
            "ingested_at",
            DataType::Timestamp(TimeUnit::Nanosecond, Some("UTC".into())),
        ),
        // Format-specific extras that have no column of their own
        optional("metadata_json", DataType::Utf8),
    ])
}

pub fn episodes_schema() -> Schema {
    Schema::new(vec![
        required("episode_id", DataType::Utf8),
        required("session_id", DataType::Utf8),
        required("episode_index", DataType::Int64),
        optional("task", DataType::Utf8),
        // Dataset split from the source, such as "train" or "test"
        optional("split", DataType::Utf8),
        optional("start_timestamp_ns", DataType::Int64),
        optional("end_timestamp_ns", DataType::Int64),
        optional("frame_count", DataType::Int64),
    ])
}

pub fn signals_schema() -> Schema {
    Schema::new(vec![
        required("session_id", DataType::Utf8),
        required("signal", DataType::Utf8),
        // Source type, e.g. "sensor_msgs/msg/JointState", "rerun.components.Scalar", "float32"
        optional("source_message_type", DataType::Utf8),
        // Names of each element of `values`, e.g. joint names
        optional("value_names", list_of(DataType::Utf8)),
        // One of SIGNAL_ROLES, or null when the source does not say
        optional("role", DataType::Utf8),
        // Unit of every element of `values`, e.g. "rad/s"; null when the source does not define it
        optional("unit", DataType::Utf8),
    ])
}

pub fn timeseries_schema() -> Schema {
    Schema::new(vec![
        required("session_id", DataType::Utf8),
        required("episode_id", DataType::Utf8),
        required("signal", DataType::Utf8),
        required("timestamp_ns", DataType::Int64),
        // Source frame number when the format has one (LeRobot), otherwise null
        optional("source_frame_index", DataType::Int64),
        required("values", list_of(DataType::Float64)),
    ])
}

pub fn video_segments_schema() -> Schema {
    Schema::new(vec![
        required("segment_id", DataType::Utf8),
        required("session_id", DataType::Utf8),
        required("episode_id", DataType::Utf8),
        required("camera", DataType::Utf8),
        required("segment_index", DataType::Int64),
        required("start_timestamp_ns", DataType::Int64),
        required("end_timestamp_ns", DataType::Int64),
        required("frame_count", DataType::Int64),
        required("container", DataType::Utf8),
        required("codec", DataType::Utf8),
        required("width_px", DataType::Int32),
        required("height_px", DataType::Int32),
        blob(CLIP_COLUMN),
    ])
}

pub fn video_frames_schema() -> Schema {
    Schema::new(vec![
        required("session_id", DataType::Utf8),
        required("episode_id", DataType::Utf8),
        required("camera", DataType::Utf8),
        required("frame_index", DataType::Int64),
        required("timestamp_ns", DataType::Int64),
        required("segment_id", DataType::Utf8),
        // Position of the frame inside its clip, in decode order
        required("frame_index_in_segment", DataType::Int64),
        // Presentation timestamp inside the clip, in microseconds
        required("presentation_timestamp_us", DataType::Int64),
        required("is_keyframe", DataType::Boolean),
    ])
}

pub fn logs_schema() -> Schema {
    Schema::new(vec![
        required("session_id", DataType::Utf8),
        required("episode_id", DataType::Utf8),
        required("timestamp_ns", DataType::Int64),
        // Where the line was recorded: the topic or entity path, e.g. "/rosout"
        required("source", DataType::Utf8),
        // One of LOG_LEVELS, or null when the source does not say
        optional("level", DataType::Utf8),
        // Who wrote the line, such as the ROS node name
        optional("logger", DataType::Utf8),
        required("message", DataType::Utf8),
        // The rest of a structured line, such as the file, function and line number, as JSON
        optional("fields_json", DataType::Utf8),
    ])
}

pub fn point_clouds_schema() -> Schema {
    Schema::new(vec![
        required("session_id", DataType::Utf8),
        required("episode_id", DataType::Utf8),
        required("timestamp_ns", DataType::Int64),
        // The topic or entity path, e.g. "/lidar/top/points"
        required("source", DataType::Utf8),
        // The coordinate frame the points are in, when the source names it
        optional("frame_id", DataType::Utf8),
        required("point_count", DataType::Int64),
        // Bytes per point in `points`
        required("point_step", DataType::Int32),
        // Each point's fields as JSON: [{"name": "x", "offset": 0, "type": "float32", "count": 1}],
        // with types from POINT_FIELD_TYPES
        required("point_fields_json", DataType::Utf8),
        // point_count points of point_step bytes each, little-endian, without row padding
        blob(POINTS_COLUMN),
    ])
}

/// The schema of one of [`TABLES`].
pub fn table_schema(table: &str) -> Option<Schema> {
    Some(match table {
        SESSIONS => sessions_schema(),
        EPISODES => episodes_schema(),
        SIGNALS => signals_schema(),
        TIMESERIES => timeseries_schema(),
        VIDEO_SEGMENTS => video_segments_schema(),
        VIDEO_FRAMES => video_frames_schema(),
        LOGS => logs_schema(),
        POINT_CLOUDS => point_clouds_schema(),
        _ => return None,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_table_has_a_schema_with_unique_columns() {
        for table in TABLES {
            let schema = table_schema(table).unwrap();
            let mut names: Vec<&String> = schema.fields().iter().map(|f| f.name()).collect();
            let count = names.len();
            names.sort();
            names.dedup();
            assert_eq!(names.len(), count, "{table}");
        }
        assert!(table_schema("nope").is_none());
    }

    #[test]
    fn same_major_version_is_compatible() {
        assert!(is_compatible("1.0.0"));
        assert!(is_compatible("1.9.3"));
        assert!(!is_compatible("2.0.0"));
        assert!(!is_compatible("10.1.0"));
        assert!(!is_compatible(""));
    }

    #[test]
    fn episode_ids_pad_the_index() {
        assert_eq!(episode_id("uploads/a", 7), "uploads/a/000007");
    }
}
