//! The cross-language contract: tables the Python converters wrote, read by this crate.
//!
//! Set RECORDING_LANCE_CONTRACT_STORE to a store from scripts/write-contract-store.sh, as CI does;
//! without it the test is skipped.

#![cfg(feature = "reader")]

use std::collections::{BTreeSet, HashMap};

use arrow_schema::Schema;
use lance::deps::arrow_array::{Array, RecordBatch, StringArray};
use recording_lance_core::reader::RecordingStore;
use recording_lance_core::{
    BLOB_COLUMNS, LOG_LEVELS, LOGS, POINT_CLOUDS, SESSIONS, SOURCE_FORMATS, TABLES, VIDEO_FRAMES,
    VIDEO_SEGMENTS, is_compatible, table_schema,
};

async fn read(store: &RecordingStore, table: &str, columns: &[&str]) -> RecordBatch {
    let dataset = store.open(table).await.unwrap();
    let mut scanner = dataset.scan();
    scanner.project(columns).unwrap();
    scanner.try_into_batch().await.unwrap()
}

fn strings(batch: &RecordBatch, name: &str) -> Vec<String> {
    let column = batch
        .column_by_name(name)
        .unwrap()
        .as_any()
        .downcast_ref::<StringArray>()
        .unwrap();
    (0..column.len())
        .map(|row| column.value(row).to_string())
        .collect()
}

#[tokio::test(flavor = "multi_thread")]
async fn tables_written_by_the_python_converters_read_back() {
    let Ok(root) = std::env::var("RECORDING_LANCE_CONTRACT_STORE") else {
        eprintln!("RECORDING_LANCE_CONTRACT_STORE is not set; skipping the contract test");
        return;
    };
    let store = RecordingStore::new(root, HashMap::new());

    // Every table has every column of its schema, with the same type and nullability
    for table in TABLES {
        let dataset = store.open(table).await.unwrap();
        let found = Schema::from(dataset.schema());
        for expected in table_schema(table).unwrap().fields() {
            let actual = found
                .field_with_name(expected.name())
                .unwrap_or_else(|_| panic!("{table} has no column {}", expected.name()));
            assert_eq!(
                actual.is_nullable(),
                expected.is_nullable(),
                "{table}.{}",
                expected.name()
            );
            // Lance stores a blob column in its own layout, not as the logical struct
            if !BLOB_COLUMNS.contains(&expected.name().as_str()) {
                assert_eq!(
                    actual.data_type(),
                    expected.data_type(),
                    "{table}.{}",
                    expected.name()
                );
            }
        }
    }

    // Every converter wrote a session, with a schema version this crate reads
    let sessions = read(
        &store,
        SESSIONS,
        &["session_id", "source_format", "schema_version"],
    )
    .await;
    let formats: BTreeSet<String> = strings(&sessions, "source_format").into_iter().collect();
    assert_eq!(
        formats,
        SOURCE_FORMATS
            .iter()
            .map(|format| format.to_string())
            .collect()
    );
    assert!(
        strings(&sessions, "schema_version")
            .iter()
            .all(|version| is_compatible(version))
    );

    // The MCAP and RRD samples record log lines, each with a known level
    let logs = read(&store, LOGS, &["session_id", "level"]).await;
    let logged: BTreeSet<String> = strings(&logs, "session_id").into_iter().collect();
    assert_eq!(
        logged,
        BTreeSet::from(["contract/mcap".to_string(), "contract/rrd".to_string()])
    );
    assert!(
        strings(&logs, "level")
            .iter()
            .all(|level| LOG_LEVELS.contains(&level.as_str()))
    );

    // The MCAP sample records point clouds
    let clouds = read(&store, POINT_CLOUDS, &["session_id"]).await;
    let clouded: BTreeSet<String> = strings(&clouds, "session_id").into_iter().collect();
    assert_eq!(clouded, BTreeSet::from(["contract/mcap".to_string()]));

    // Every episode camera's clips are MP4s whose frames video_frames lists
    let segments = read(&store, VIDEO_SEGMENTS, &["episode_id", "camera"]).await;
    let cameras: BTreeSet<(String, String)> = strings(&segments, "episode_id")
        .into_iter()
        .zip(strings(&segments, "camera"))
        .collect();
    assert!(!cameras.is_empty(), "no converter wrote video");
    let frames = read(&store, VIDEO_FRAMES, &["episode_id", "camera"]).await;
    let frame_rows: Vec<(String, String)> = strings(&frames, "episode_id")
        .into_iter()
        .zip(strings(&frames, "camera"))
        .collect();
    for (episode_id, camera) in &cameras {
        let clips = store.episode_clips(episode_id, camera).await.unwrap();
        assert!(!clips.is_empty());
        for clip in &clips {
            // An MP4 starts with its ftyp box
            assert_eq!(&clip.bytes[4..8], b"ftyp", "{}", clip.segment_id);
            assert!(!clip.frame_times_ns.is_empty(), "{}", clip.segment_id);
        }
        let listed = frame_rows
            .iter()
            .filter(|row| (&row.0, &row.1) == (episode_id, camera))
            .count();
        let read: usize = clips.iter().map(|clip| clip.frame_times_ns.len()).sum();
        assert_eq!(read, listed, "{episode_id} {camera}");
    }
}
