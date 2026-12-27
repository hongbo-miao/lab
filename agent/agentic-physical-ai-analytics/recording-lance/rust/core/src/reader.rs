//! Read the Recording layer with the lance crate. Every read checks that the sessions it touches
//! were written with a compatible [`SCHEMA_VERSION`].

use std::collections::{BTreeMap, HashMap};
use std::sync::Arc;

use lance::Dataset;
use lance::dataset::builder::DatasetBuilder;
use lance::deps::arrow_array::{Array, Int64Array, RecordBatch, StringArray, UInt64Array};

use crate::schema::{
    CLIP_COLUMN, SCHEMA_VERSION, SESSIONS, VIDEO_FRAMES, VIDEO_SEGMENTS, is_compatible,
};

#[derive(Debug, thiserror::Error)]
pub enum Error {
    #[error(transparent)]
    Lance(#[from] lance::Error),
    #[error(
        "session {session_id} was written with recording schema {found}, which this reader (schema {SCHEMA_VERSION}) cannot read"
    )]
    IncompatibleSchema { session_id: String, found: String },
    #[error("{0}")]
    Invalid(String),
}

pub type Result<T> = std::result::Result<T, Error>;

/// One MP4 clip of an episode camera, and the time of each of its frames from the episode's start, in order.
#[derive(Clone, Debug)]
pub struct Clip {
    pub segment_id: String,
    pub bytes: Vec<u8>,
    pub frame_times_ns: Vec<i64>,
}

/// The Recording layer's tables under one root: a local folder or an object store URI.
#[derive(Clone, Debug)]
pub struct RecordingStore {
    root: String,
    storage_options: HashMap<String, String>,
}

/// Quote text as a Lance filter string literal.
fn literal(text: &str) -> String {
    format!("'{}'", text.replace('\'', "''"))
}

fn column<'a, T: 'static>(batch: &'a RecordBatch, name: &str) -> Result<&'a T> {
    batch
        .column_by_name(name)
        .and_then(|column| column.as_any().downcast_ref::<T>())
        .ok_or_else(|| Error::Invalid(format!("column {name} is missing or has another type")))
}

impl RecordingStore {
    /// `storage_options` are lance's, such as aws_endpoint; empty for a local folder.
    pub fn new(root: impl Into<String>, storage_options: HashMap<String, String>) -> Self {
        Self {
            root: root.into().trim_end_matches('/').to_string(),
            storage_options,
        }
    }

    pub fn table_uri(&self, table: &str) -> String {
        format!("{}/{table}.lance", self.root)
    }

    pub async fn open(&self, table: &str) -> Result<Arc<Dataset>> {
        let dataset = DatasetBuilder::from_uri(self.table_uri(table))
            .with_storage_options(self.storage_options.clone())
            .load()
            .await?;
        Ok(Arc::new(dataset))
    }

    async fn scan(
        &self,
        dataset: &Dataset,
        filter: &str,
        columns: &[&str],
        row_ids: bool,
    ) -> Result<RecordBatch> {
        let mut scanner = dataset.scan();
        scanner.filter(filter)?.project(columns)?;
        if row_ids {
            scanner.with_row_id();
        }
        Ok(scanner.try_into_batch().await?)
    }

    /// Fail unless every one of these sessions was written with a compatible schema.
    pub async fn check_sessions(&self, session_ids: &[&str]) -> Result<()> {
        if session_ids.is_empty() {
            return Ok(());
        }
        let quoted: Vec<String> = session_ids.iter().map(|id| literal(id)).collect();
        let sessions = self.open(SESSIONS).await?;
        let batch = self
            .scan(
                &sessions,
                &format!("_session_id IN ({})", quoted.join(", ")),
                &["_session_id", "_schema_version"],
                false,
            )
            .await?;
        let (ids, versions) = (
            column::<StringArray>(&batch, "_session_id")?,
            column::<StringArray>(&batch, "_schema_version")?,
        );
        for row in 0..batch.num_rows() {
            if !is_compatible(versions.value(row)) {
                return Err(Error::IncompatibleSchema {
                    session_id: ids.value(row).to_string(),
                    found: versions.value(row).to_string(),
                });
            }
        }
        Ok(())
    }

    /// An episode camera's clips from video_segments in order, each with its frames'
    /// times from video_frames. Empty when the episode has no such camera.
    pub async fn episode_clips(&self, episode_id: &str, camera: &str) -> Result<Vec<Clip>> {
        let filter = format!(
            "_episode_id = {} AND camera = {}",
            literal(episode_id),
            literal(camera)
        );
        let segments = self.open(VIDEO_SEGMENTS).await?;
        let batch = self
            .scan(
                &segments,
                &filter,
                &["_segment_id", "_session_id", "_segment_index"],
                true,
            )
            .await?;
        if batch.num_rows() == 0 {
            return Ok(Vec::new());
        }
        let (ids, sessions, indexes, row_ids) = (
            column::<StringArray>(&batch, "_segment_id")?,
            column::<StringArray>(&batch, "_session_id")?,
            column::<Int64Array>(&batch, "_segment_index")?,
            column::<UInt64Array>(&batch, "_rowid")?,
        );
        let mut session_ids: Vec<&str> = (0..batch.num_rows())
            .map(|row| sessions.value(row))
            .collect();
        session_ids.sort_unstable();
        session_ids.dedup();
        self.check_sessions(&session_ids).await?;

        let frames = self.open(VIDEO_FRAMES).await?;
        let frames_batch = self
            .scan(
                &frames,
                &filter,
                &["_segment_id", "_relative_time_ns"],
                false,
            )
            .await?;
        let (frame_segments, times) = (
            column::<StringArray>(&frames_batch, "_segment_id")?,
            column::<Int64Array>(&frames_batch, "_relative_time_ns")?,
        );
        let mut frame_times: BTreeMap<&str, Vec<i64>> = BTreeMap::new();
        for row in 0..frames_batch.num_rows() {
            frame_times
                .entry(frame_segments.value(row))
                .or_default()
                .push(times.value(row));
        }

        let mut order: Vec<usize> = (0..batch.num_rows()).collect();
        order.sort_by_key(|&row| indexes.value(row));
        let wanted: Vec<u64> = order.iter().map(|&row| row_ids.value(row)).collect();
        let blobs = segments.take_blobs(&wanted, CLIP_COLUMN).await?;
        let mut clips = Vec::with_capacity(order.len());
        for (&row, blob) in order.iter().zip(blobs) {
            let segment_id = ids.value(row);
            let blob =
                blob.ok_or_else(|| Error::Invalid(format!("segment {segment_id} has no clip")))?;
            let mut frame_times_ns = frame_times.remove(segment_id).unwrap_or_default();
            frame_times_ns.sort_unstable();
            clips.push(Clip {
                segment_id: segment_id.to_string(),
                bytes: blob.read().await?.to_vec(),
                frame_times_ns,
            });
        }
        Ok(clips)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn literals_escape_quotes() {
        assert_eq!(literal("it's"), "'it''s'");
    }

    #[test]
    fn uris_join_without_double_slashes() {
        let store = RecordingStore::new("s3://bucket/recording/", HashMap::new());
        assert_eq!(
            store.table_uri(VIDEO_SEGMENTS),
            "s3://bucket/recording/video_segments.lance"
        );
    }
}
