//! DuckDB over the Lance tables in the store, with one view per table.
//!
//! Each layer folder (canonical/, derived/) is attached as a Lance directory namespace, so tables
//! are found by name; every table found gets a view of the same name for agents' SQL. The store's
//! objects are also read directly, to tell each table's current version.

use std::collections::BTreeMap;
use std::env;
use std::sync::{Arc, Mutex};

use anyhow::{Context, Result, anyhow};
use duckdb::{Connection, ToSql};
use object_store::ObjectStore;
use object_store::aws::AmazonS3Builder;
use object_store::local::LocalFileSystem;
use object_store::path::Path;
use serde_json::Value;
use tokio::runtime::Handle;

/// Layer folders in the store; each is attached as a Lance namespace of the same name.
pub const LAYERS: [&str; 2] = ["canonical", "derived"];

#[derive(Clone, Debug)]
pub struct StoreConfig {
    pub uri: String,
    pub endpoint: Option<String>,
    pub access_key_id: String,
    pub secret_access_key: String,
    pub region: String,
}

impl StoreConfig {
    pub fn from_env() -> Self {
        Self {
            uri: env::var("STORE_URI")
                .unwrap_or_else(|_| "s3://agentic-physical-ai-analytics".to_string())
                .trim_end_matches('/')
                .to_string(),
            endpoint: env::var("AWS_ENDPOINT_URL").ok(),
            access_key_id: env::var("AWS_ACCESS_KEY_ID").unwrap_or_default(),
            secret_access_key: env::var("AWS_SECRET_ACCESS_KEY").unwrap_or_default(),
            region: env::var("AWS_REGION").unwrap_or_else(|_| "us-west-2".to_string()),
        }
    }
}

/// Quote text as a SQL string literal.
pub fn literal(text: &str) -> String {
    format!("'{}'", text.replace('\'', "''"))
}

pub fn install_extensions() -> Result<()> {
    let connection = Connection::open_in_memory()?;
    connection.execute_batch("INSTALL lance;")?;
    Ok(())
}

pub struct Store {
    config: StoreConfig,
    connection: Mutex<Connection>,
    objects: Arc<dyn ObjectStore>,
    /// Where the store starts in `objects`: the bucket's key prefix, or the local folder
    prefix: Path,
    runtime: Handle,
}

/// The table version a file in a Lance table's `_versions/` folder holds. Lance names manifests
/// either `{version}.manifest` or, so the newest lists first, `{u64::MAX - version}` zero-padded
/// to 20 digits.
pub fn manifest_version(file_name: &str) -> Option<u64> {
    let stem = file_name.strip_suffix(".manifest")?;
    let number: u64 = stem.parse().ok()?;
    Some(if stem.len() == 20 && number > u64::MAX / 2 {
        u64::MAX - number
    } else {
        number
    })
}

fn object_store_for(config: &StoreConfig) -> Result<(Arc<dyn ObjectStore>, Path)> {
    if let Some(location) = config.uri.strip_prefix("s3://") {
        let (bucket, prefix) = location.split_once('/').unwrap_or((location, ""));
        let mut builder = AmazonS3Builder::new()
            .with_bucket_name(bucket)
            .with_region(&config.region)
            .with_access_key_id(&config.access_key_id)
            .with_secret_access_key(&config.secret_access_key);
        if let Some(endpoint) = &config.endpoint {
            builder = builder
                .with_endpoint(endpoint)
                .with_allow_http(endpoint.starts_with("http://"))
                .with_virtual_hosted_style_request(false);
        }
        return Ok((Arc::new(builder.build()?), Path::from(prefix)));
    }
    let root = std::fs::canonicalize(&config.uri)
        .with_context(|| format!("open the store folder {}", config.uri))?;
    Ok((
        Arc::new(LocalFileSystem::new_with_prefix(root)?),
        Path::default(),
    ))
}

impl Store {
    /// Open the store; call from within a Tokio runtime, whose handle object reads use.
    pub fn open(config: StoreConfig) -> Result<Self> {
        let (objects, prefix) = object_store_for(&config)?;
        let connection = Connection::open_in_memory()?;
        // UTC keeps timestamps the same type as the tables the store build writes
        connection
            .execute_batch("INSTALL lance; LOAD lance; SET TimeZone = 'UTC';")
            .context("load the lance extension")?;
        if config.uri.starts_with("s3://") {
            let endpoint = config.endpoint.clone().unwrap_or_default();
            let bucket = config
                .uri
                .trim_start_matches("s3://")
                .split('/')
                .next()
                .unwrap_or_default();
            connection.execute_batch(&format!(
                "CREATE OR REPLACE SECRET store (TYPE lance, aws_access_key_id {}, aws_secret_access_key {}, aws_endpoint {}, aws_region {}, allow_http {}, SCOPE {});",
                literal(&config.access_key_id),
                literal(&config.secret_access_key),
                literal(&endpoint),
                literal(&config.region),
                literal(if endpoint.starts_with("http://") { "true" } else { "false" }),
                literal(&format!("s3://{bucket}/")),
            ))?;
        }
        // Queries come from agents: they must not read local files, such as this process's
        // environment, or undo these settings. Lance reads the store through its own client.
        connection.execute_batch(
            "SET disabled_filesystems = 'LocalFileSystem'; SET lock_configuration = true;",
        )?;
        let store = Self {
            config,
            connection: Mutex::new(connection),
            objects,
            prefix,
            runtime: Handle::current(),
        };
        let tables = store.refresh_views()?;
        if tables.is_empty() {
            tracing::warn!("No tables in the store yet; materialize the store-build assets");
        }
        Ok(store)
    }

    pub fn table_uri(&self, layer: &str, name: &str) -> String {
        format!("{}/{layer}/{name}.lance", self.config.uri)
    }

    /// Attach each layer again, so new tables show, and give every table a view of its name.
    /// Returns the tables found, as (layer, name).
    pub fn refresh_views(&self) -> Result<Vec<(String, String)>> {
        let connection = self.lock()?;
        let mut found = Vec::new();
        for layer in LAYERS {
            connection.execute_batch(&format!("DETACH DATABASE IF EXISTS {layer};"))?;
            let attach = format!(
                "ATTACH {} AS {layer} (TYPE lance);",
                literal(&format!("{}/{layer}", self.config.uri))
            );
            if let Err(error) = connection.execute_batch(&attach) {
                tracing::warn!(%error, layer, "Layer not in the store yet");
                continue;
            }
            let names: Vec<String> = connection
                .prepare(
                    "SELECT table_name FROM duckdb_tables() WHERE database_name = ? ORDER BY 1",
                )?
                .query_map([layer], |row| row.get(0))?
                .collect::<Result<_, _>>()?;
            for name in names {
                connection.execute_batch(&format!(
                    "CREATE OR REPLACE VIEW memory.main.\"{name}\" AS SELECT * FROM {layer}.main.\"{name}\";"
                ))?;
                found.push((layer.to_string(), name));
            }
        }
        Ok(found)
    }

    fn path(&self, relative: &str) -> Path {
        self.prefix
            .parts()
            .chain(Path::from(relative).parts())
            .collect()
    }

    /// The current version of every Lance table in the layers, by "layer/table", except those
    /// named in `except`. Call from a blocking thread, not from async code.
    pub fn table_versions(&self, except: &[&str]) -> Result<BTreeMap<String, u64>> {
        self.runtime.block_on(async {
            let mut versions = BTreeMap::new();
            for layer in LAYERS {
                let listing = self
                    .objects
                    .list_with_delimiter(Some(&self.path(layer)))
                    .await?;
                for folder in listing.common_prefixes {
                    let Some(table) = folder
                        .filename()
                        .and_then(|name| name.strip_suffix(".lance"))
                    else {
                        continue;
                    };
                    let key = format!("{layer}/{table}");
                    if except.contains(&key.as_str()) {
                        continue;
                    }
                    let manifests = self
                        .objects
                        .list_with_delimiter(Some(&folder.clone().join("_versions")))
                        .await?;
                    if let Some(version) = manifests
                        .objects
                        .iter()
                        .filter_map(|meta| manifest_version(meta.location.filename()?))
                        .max()
                    {
                        versions.insert(key, version);
                    }
                }
            }
            Ok(versions)
        })
    }

    pub fn lock(&self) -> Result<std::sync::MutexGuard<'_, Connection>> {
        self.connection
            .lock()
            .map_err(|_| anyhow!("database connection lock poisoned"))
    }
}

/// Run a query and return its rows as a JSON array of objects.
pub fn rows_json(connection: &Connection, sql: &str, params: &[&dyn ToSql]) -> Result<Value> {
    let wrapped =
        format!("SELECT CAST(coalesce(to_json(list(t)), '[]') AS VARCHAR) FROM ({sql}) t");
    let text: String = connection
        .query_row(&wrapped, params, |row| row.get(0))
        .with_context(|| format!("query failed: {sql}"))?;
    Ok(serde_json::from_str(&text)?)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn connection() -> Connection {
        let connection = Connection::open_in_memory().unwrap();
        connection
            .execute_batch("CREATE TABLE t AS SELECT 1 AS a, 'x' AS b")
            .unwrap();
        connection
    }

    #[test]
    fn rows_come_back_as_json_objects() {
        let rows = rows_json(&connection(), "SELECT a, b FROM t WHERE a = ?", &[&1]).unwrap();
        assert_eq!(rows, serde_json::json!([{"a": 1, "b": "x"}]));
        let none = rows_json(&connection(), "SELECT a FROM t WHERE a = 2", &[]).unwrap();
        assert_eq!(none, serde_json::json!([]));
    }

    #[test]
    fn literals_escape_quotes() {
        assert_eq!(literal("it's"), "'it''s'");
    }

    #[test]
    fn manifest_names_give_versions() {
        assert_eq!(manifest_version("18446744073709551611.manifest"), Some(4));
        assert_eq!(manifest_version("18446744073709551614.manifest"), Some(1));
        assert_eq!(manifest_version("12.manifest"), Some(12));
        assert_eq!(manifest_version("version_hint.json"), None);
    }

    #[tokio::test(flavor = "multi_thread")]
    async fn table_versions_reads_the_newest_manifest_of_each_table() {
        let folder = tempfile::tempdir().unwrap();
        for (table, versions) in [("derived/pairs", [2u64, 3]), ("derived/findings", [1, 7])] {
            let manifests = folder.path().join(format!("{table}.lance/_versions"));
            std::fs::create_dir_all(&manifests).unwrap();
            for version in versions {
                std::fs::write(
                    manifests.join(format!("{:020}.manifest", u64::MAX - version)),
                    b"",
                )
                .unwrap();
            }
        }
        let store = Store::open(StoreConfig {
            uri: folder.path().to_string_lossy().into_owned(),
            endpoint: None,
            access_key_id: String::new(),
            secret_access_key: String::new(),
            region: "us-west-2".to_string(),
        })
        .unwrap();
        let versions = tokio::task::spawn_blocking(move || {
            store.table_versions(&["derived/findings"]).unwrap()
        })
        .await
        .unwrap();
        assert_eq!(versions, BTreeMap::from([("derived/pairs".to_string(), 3)]));
    }
}
