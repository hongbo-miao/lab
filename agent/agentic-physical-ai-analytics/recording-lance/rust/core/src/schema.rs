//! The Recording layer's tables, the single definition both the Python writer and the Rust
//! readers use.
//!
//! Every converter (LeRobot v3, MCAP, RRD) writes exactly these tables with exactly these schemas,
//! so the tables look the same no matter which source format it came from.
//!
//! - Columns this pipeline adds start with an underscore; columns copied from the source keep plain
//!   names.
//! - `_relative_time_ns` is int64 nanoseconds from the episode's start, for every format. The real
//!   start time, when known, is `start_time_ns` in Postgres (`recording_episodes`).
//! - `signals.unit` is set only when the source defines it, such as ROS messages under REP 103; a
//!   converter never guesses one.
//! - `_episode_id` is `{_session_id}/{episode_index:06}`.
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

use arrow_schema::{DataType, Field, Fields, Schema};

/// Written to every session row; readers accept sessions with the same major version.
pub const SCHEMA_VERSION: &str = "2.0.0";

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
/// What the robot sensed and what it was told to do, as LeRobot's observation.* and action keys
pub const SIGNAL_ROLES: [&str; 2] = ["observation", "action"];
/// Severity of a log line, lowest first; converters map their format's levels onto these
pub const LOG_LEVELS: [&str; 6] = ["trace", "debug", "info", "warn", "error", "fatal"];

/// The column holding each video segment's MP4 clip.
pub const CLIP_COLUMN: &str = "_clip";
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

/// zstd level 3 on every column but the blobs, which Lance stores in their own layout. On real robot
/// signals (DROID) it made a table of float columns 57% smaller, and faster to write and read.
fn compressed(field: Field) -> Field {
    field.with_metadata(HashMap::from([
        ("lance-encoding:compression".to_string(), "zstd".to_string()),
        (
            "lance-encoding:compression-level".to_string(),
            "3".to_string(),
        ),
    ]))
}

fn required(name: &str, data_type: DataType) -> Field {
    compressed(Field::new(name, data_type, false))
}

fn optional(name: &str, data_type: DataType) -> Field {
    compressed(Field::new(name, data_type, true))
}

fn list_of(data_type: DataType) -> DataType {
    DataType::List(Arc::new(Field::new_list_field(data_type, true)))
}

/// A Lance blob v2 column, as Python's `lance.blob_field` makes it.
fn blob(name: &str) -> Field {
    let fields = Fields::from(vec![
        Field::new("data", DataType::LargeBinary, true),
        Field::new("uri", DataType::Utf8, true),
        Field::new("position", DataType::UInt64, true),
        Field::new("size", DataType::UInt64, true),
    ]);
    Field::new(name, DataType::Struct(fields), false).with_metadata(HashMap::from([(
        "ARROW:extension:name".to_string(),
        BLOB_V2_EXTENSION.to_string(),
    )]))
}

pub fn sessions_schema() -> Schema {
    Schema::new(vec![
        required("_session_id", DataType::Utf8),
        // One of SOURCE_FORMATS
        required("_source_format", DataType::Utf8),
        required("_source_uri", DataType::Utf8),
        // One of ORIGINS
        optional("_origin", DataType::Utf8),
        optional("platform_id", DataType::Utf8),
        optional("platform_type", DataType::Utf8),
        optional("frame_rate_hz", DataType::Float64),
        required("_schema_version", DataType::Utf8),
        // Format-specific extras that have no column of their own
        optional("_metadata_json", DataType::Utf8),
    ])
}

pub fn episodes_schema() -> Schema {
    Schema::new(vec![
        required("_episode_id", DataType::Utf8),
        required("_session_id", DataType::Utf8),
        required("episode_index", DataType::Int64),
        optional("task", DataType::Utf8),
        // Dataset split from the source, such as "train" or "test"
        optional("split", DataType::Utf8),
        // From the first sample to the last
        optional("_duration_ns", DataType::Int64),
        optional("frame_count", DataType::Int64),
    ])
}

pub fn signals_schema() -> Schema {
    Schema::new(vec![
        required("_session_id", DataType::Utf8),
        required("signal", DataType::Utf8),
        // Source type, e.g. "sensor_msgs/msg/JointState", "rerun.components.Scalar", "float32"
        optional("source_message_type", DataType::Utf8),
        // Names of each element of `values`, e.g. joint names
        optional("value_names", list_of(DataType::Utf8)),
        // One of SIGNAL_ROLES, or null when the source does not say
        optional("_role", DataType::Utf8),
        // Unit of every element of `values`, e.g. "rad/s"; null when the source does not define it
        optional("unit", DataType::Utf8),
    ])
}

pub fn timeseries_schema() -> Schema {
    Schema::new(vec![
        required("_session_id", DataType::Utf8),
        required("_episode_id", DataType::Utf8),
        required("signal", DataType::Utf8),
        required("_relative_time_ns", DataType::Int64),
        required("values", list_of(DataType::Float64)),
    ])
}

pub fn video_segments_schema() -> Schema {
    Schema::new(vec![
        required("_segment_id", DataType::Utf8),
        required("_session_id", DataType::Utf8),
        required("_episode_id", DataType::Utf8),
        required("camera", DataType::Utf8),
        required("_segment_index", DataType::Int64),
        // When the clip starts
        required("_relative_time_ns", DataType::Int64),
        // From its first frame to its last
        required("_duration_ns", DataType::Int64),
        required("_frame_count", DataType::Int64),
        required("_codec", DataType::Utf8),
        required("width_px", DataType::Int32),
        required("height_px", DataType::Int32),
        blob(CLIP_COLUMN),
    ])
}

pub fn video_frames_schema() -> Schema {
    Schema::new(vec![
        required("_session_id", DataType::Utf8),
        required("_episode_id", DataType::Utf8),
        required("_segment_id", DataType::Utf8),
        required("camera", DataType::Utf8),
        required("frame_index", DataType::Int64),
        required("_relative_time_ns", DataType::Int64),
        // Time from the clip's start, in whole microseconds as MP4 keeps it. Frames with the same
        // _relative_time_ns are 1 microsecond apart here, so this finds the exact frame
        required("_clip_time_ns", DataType::Int64),
    ])
}

pub fn logs_schema() -> Schema {
    Schema::new(vec![
        required("_session_id", DataType::Utf8),
        required("_episode_id", DataType::Utf8),
        required("_relative_time_ns", DataType::Int64),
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
        required("_session_id", DataType::Utf8),
        required("_episode_id", DataType::Utf8),
        required("_relative_time_ns", DataType::Int64),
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
    fn every_column_but_blobs_is_compressed_with_zstd() {
        for table in TABLES {
            for field in table_schema(table).unwrap().fields() {
                let compression = field.metadata().get("lance-encoding:compression");
                let expected = (!BLOB_COLUMNS.contains(&field.name().as_str())).then_some("zstd");
                assert_eq!(
                    compression.map(String::as_str),
                    expected,
                    "{table}.{}",
                    field.name()
                );
            }
        }
    }

    #[test]
    fn same_major_version_is_compatible() {
        assert!(is_compatible("2.0.0"));
        assert!(is_compatible("2.9.3"));
        assert!(!is_compatible("1.3.0"));
        assert!(!is_compatible("20.1.0"));
        assert!(!is_compatible(""));
    }

    #[test]
    fn episode_ids_pad_the_index() {
        assert_eq!(episode_id("uploads/a", 7), "uploads/a/000007");
    }
}
