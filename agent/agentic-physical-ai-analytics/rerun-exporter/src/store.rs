//! The store: Lance tables read through DuckDB, video clips read from the Recording layer with
//! recording-lance-core, and cached recordings read and written through `object_store`.
//!
//! STORE_URI is s3://agentic-physical-ai-analytics in the cluster; tests point it at a local folder.

use std::collections::HashMap;
use std::env;
use std::sync::Arc;
use std::time::SystemTime;

use anyhow::{Context, Result};
use duckdb::Connection;
use futures::TryStreamExt;
use object_store::aws::AmazonS3Builder;
use object_store::local::LocalFileSystem;
use object_store::path::Path;
use object_store::{GetResult, ObjectStore, ObjectStoreExt, PutPayload};
use recording_lance_core::reader::{Clip, RecordingStore};
use tokio::runtime::Handle;

/// Layer folders in the store; each is attached as a Lance namespace of the same name.
pub const LAYERS: [&str; 2] = ["canonical", "derived"];
/// The Recording layer's folder, which holds the video clips
const RECORDING_LAYER: &str = "recording";

#[derive(Clone, Debug)]
pub struct StoreConfig {
    pub uri: String,
    pub endpoint: String,
    pub access_key_id: String,
    pub secret_access_key: String,
    pub region: String,
}

impl StoreConfig {
    pub fn from_env() -> Self {
        Self {
            uri: env::var("STORE_URI")
                .unwrap_or_else(|_| "s3://agentic-physical-ai-analytics".to_string()),
            endpoint: env::var("AWS_ENDPOINT_URL").unwrap_or_default(),
            access_key_id: env::var("AWS_ACCESS_KEY_ID").unwrap_or_default(),
            secret_access_key: env::var("AWS_SECRET_ACCESS_KEY").unwrap_or_default(),
            region: env::var("AWS_REGION").unwrap_or_else(|_| "us-west-2".to_string()),
        }
    }

    #[cfg(test)]
    pub fn local(root: &std::path::Path) -> Self {
        Self {
            uri: root.display().to_string(),
            endpoint: String::new(),
            access_key_id: String::new(),
            secret_access_key: String::new(),
            region: String::new(),
        }
    }
}

/// Quote text as a SQL string literal.
pub fn literal(text: &str) -> String {
    format!("'{}'", text.replace('\'', "''"))
}

/// Quote text as a SQL identifier.
pub fn identifier(text: &str) -> String {
    format!("\"{}\"", text.replace('"', "\"\""))
}

pub fn install_extensions() -> Result<()> {
    Connection::open_in_memory()?.execute_batch("INSTALL lance;")?;
    Ok(())
}

pub struct Store {
    config: StoreConfig,
    /// The store's bucket, for an s3:// store
    bucket: Option<String>,
    /// Object paths are relative to this prefix: the store root inside the bucket or folder
    prefix: Path,
    objects: Arc<dyn ObjectStore>,
    recording: RecordingStore,
    /// Object storage is async; the exporter's work runs on blocking threads and waits on it here
    runtime: Handle,
}

impl Store {
    pub fn open(mut config: StoreConfig, runtime: Handle) -> Result<Self> {
        config.uri = config.uri.trim_end_matches('/').to_string();
        let recording_uri = format!("{}/{RECORDING_LAYER}", config.uri);
        if let Some(location) = config.uri.strip_prefix("s3://") {
            let (bucket, prefix) = location.split_once('/').unwrap_or((location, ""));
            let storage_options = HashMap::from([
                (
                    "aws_access_key_id".to_string(),
                    config.access_key_id.clone(),
                ),
                (
                    "aws_secret_access_key".to_string(),
                    config.secret_access_key.clone(),
                ),
                ("aws_endpoint".to_string(), config.endpoint.clone()),
                ("aws_region".to_string(), config.region.clone()),
                (
                    "allow_http".to_string(),
                    config.endpoint.starts_with("http://").to_string(),
                ),
            ]);
            let s3 = Arc::new(
                AmazonS3Builder::new()
                    .with_bucket_name(bucket)
                    .with_endpoint(&config.endpoint)
                    .with_access_key_id(&config.access_key_id)
                    .with_secret_access_key(&config.secret_access_key)
                    .with_region(&config.region)
                    .with_allow_http(config.endpoint.starts_with("http://"))
                    .build()
                    .context("configure the object store client")?,
            );
            Ok(Self {
                bucket: Some(bucket.to_string()),
                prefix: Path::from(prefix),
                objects: s3,
                recording: RecordingStore::new(recording_uri, storage_options),
                config,
                runtime,
            })
        } else {
            std::fs::create_dir_all(&config.uri)?;
            Ok(Self {
                bucket: None,
                prefix: Path::default(),
                objects: Arc::new(LocalFileSystem::new_with_prefix(&config.uri)?),
                recording: RecordingStore::new(recording_uri, HashMap::new()),
                config,
                runtime,
            })
        }
    }

    /// A new DuckDB connection with each layer attached, so it sees the tables as they are now.
    pub fn connect(&self) -> Result<Connection> {
        let connection = Connection::open_in_memory()?;
        connection
            .execute_batch("INSTALL lance; LOAD lance; SET TimeZone = 'UTC';")
            .context("load the lance extension")?;
        if let Some(bucket) = &self.bucket {
            connection.execute_batch(&format!(
                "CREATE SECRET store (TYPE lance, aws_access_key_id {}, aws_secret_access_key {}, aws_endpoint {}, aws_region {}, allow_http {}, SCOPE {});",
                literal(&self.config.access_key_id),
                literal(&self.config.secret_access_key),
                literal(&self.config.endpoint),
                literal(&self.config.region),
                literal(if self.config.endpoint.starts_with("http://") { "true" } else { "false" }),
                literal(&format!("s3://{bucket}/")),
            ))?;
        }
        for layer in LAYERS {
            connection
                .execute_batch(&format!(
                    "ATTACH {} AS {layer} (TYPE lance);",
                    literal(&format!("{}/{layer}", self.config.uri))
                ))
                .with_context(|| format!("attach the store's {layer} layer"))?;
        }
        Ok(connection)
    }

    fn path(&self, relative: &str) -> Path {
        self.prefix
            .parts()
            .chain(Path::from(relative).parts())
            .collect()
    }

    pub fn exists(&self, relative: &str) -> Result<bool> {
        match self
            .runtime
            .block_on(self.objects.head(&self.path(relative)))
        {
            Ok(_) => Ok(true),
            Err(object_store::Error::NotFound { .. }) => Ok(false),
            Err(error) => Err(error.into()),
        }
    }

    pub fn put(&self, relative: &str, data: Vec<u8>) -> Result<()> {
        self.runtime.block_on(
            self.objects
                .put(&self.path(relative), PutPayload::from(data)),
        )?;
        Ok(())
    }

    /// The object, or None if there is none.
    pub async fn get(&self, relative: &str) -> Result<Option<GetResult>> {
        match self.objects.get(&self.path(relative)).await {
            Ok(result) => Ok(Some(result)),
            Err(object_store::Error::NotFound { .. }) => Ok(None),
            Err(error) => Err(error.into()),
        }
    }

    /// Delete the objects under a folder last written before `older_than`; returns how many.
    pub async fn delete_older_than(&self, folder: &str, older_than: SystemTime) -> Result<usize> {
        let expired: Vec<Path> = self
            .objects
            .list(Some(&self.path(folder)))
            .try_filter_map(|meta| async move {
                Ok((SystemTime::from(meta.last_modified) < older_than).then_some(meta.location))
            })
            .try_collect()
            .await?;
        for location in &expired {
            self.objects.delete(location).await?;
        }
        Ok(expired.len())
    }

    /// An episode camera's clips from the Recording layer, in order, with their frame times.
    pub fn recording_clips(&self, episode_id: &str, camera: &str) -> Result<Vec<Clip>> {
        Ok(self
            .runtime
            .block_on(self.recording.episode_clips(episode_id, camera))?)
    }
}

#[cfg(test)]
mod tests {
    use std::time::Duration;

    use super::*;

    #[test]
    fn quoting_escapes() {
        assert_eq!(literal("it's"), "'it''s'");
        assert_eq!(identifier("a\"b"), "\"a\"\"b\"");
    }

    #[tokio::test(flavor = "multi_thread")]
    async fn deletes_only_objects_written_before_the_cutoff() {
        let folder = tempfile::tempdir().unwrap();
        let store = Store::open(StoreConfig::local(folder.path()), Handle::current()).unwrap();
        let recordings = folder.path().join("derived/recordings");
        std::fs::create_dir_all(&recordings).unwrap();
        let day = Duration::from_secs(24 * 60 * 60);
        for (name, age) in [("old.rrd", 40 * day), ("new.rrd", day)] {
            let file = std::fs::File::create(recordings.join(name)).unwrap();
            file.set_modified(SystemTime::now() - age).unwrap();
        }
        let cutoff = SystemTime::now() - 30 * day;
        assert_eq!(
            store
                .delete_older_than("derived/recordings", cutoff)
                .await
                .unwrap(),
            1
        );
        assert!(!recordings.join("old.rrd").exists());
        assert!(recordings.join("new.rrd").exists());
    }

    #[tokio::test]
    async fn s3_paths_keep_the_store_prefix() {
        let config = StoreConfig {
            uri: "s3://bucket/some/prefix/".to_string(),
            endpoint: "http://localhost:9000".to_string(),
            access_key_id: "key".to_string(),
            secret_access_key: "secret".to_string(),
            region: "us-west-2".to_string(),
        };
        let store = Store::open(config, Handle::current()).unwrap();
        assert_eq!(
            store.path("derived/recordings/a.rrd").as_ref(),
            "some/prefix/derived/recordings/a.rrd"
        );
    }
}
