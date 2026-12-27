//! Exports episodes to Rerun: builds Rerun recordings from the Lance tables on demand, caches them
//! in the store, and serves them to the Rerun viewer.
//!
//! GET /open?real=...&sim=...&experiment=...&signals=a,b   build or reuse, then redirect to the viewer
//! GET /api/recordings?...                                  the same, answered with JSON links
//! GET /recordings/<key>.rrd                                the recording, for the viewer

mod recordings;
mod store;
#[cfg(test)]
mod test_store;
mod video;

use std::env;
use std::sync::Arc;
use std::time::{Duration, SystemTime};

use anyhow::Result;
use axum::Router;
use axum::body::Body;
use axum::extract::{Path, Query, State};
use axum::http::{StatusCode, header};
use axum::response::{IntoResponse, Json, Redirect, Response};
use axum::routing::get;
use futures::TryStreamExt;
use serde::Deserialize;
use serde_json::json;
use tracing_subscriber::EnvFilter;

use crate::recordings::{Episodes, NotFound, RECORDINGS_FOLDER};
use crate::store::{Store, StoreConfig};

#[derive(Clone)]
struct AppState {
    store: Arc<Store>,
    links: Arc<Links>,
}

/// Where a person's browser reaches the exporter and the Rerun viewer.
struct Links {
    exporter_url: String,
    viewer_url: String,
}

impl Links {
    fn from_env() -> Self {
        Self {
            exporter_url: env::var("RERUN_EXPORTER_URL")
                .unwrap_or_else(|_| "http://localhost:8090".to_string()),
            viewer_url: env::var("RERUN_VIEWER_URL")
                .unwrap_or_else(|_| "http://localhost:9090".to_string()),
        }
    }

    fn recording_url(&self, key: &str) -> String {
        format!(
            "{}/recordings/{key}.rrd",
            self.exporter_url.trim_end_matches('/')
        )
    }

    fn viewer_url(&self, key: &str) -> String {
        let recording: String =
            url::form_urlencoded::byte_serialize(self.recording_url(key).as_bytes()).collect();
        format!("{}/?url={recording}", self.viewer_url.trim_end_matches('/'))
    }
}

#[derive(Debug, Default, Deserialize)]
struct RecordingParams {
    #[serde(default)]
    real: String,
    #[serde(default)]
    sim: String,
    #[serde(default)]
    experiment: String,
    #[serde(default)]
    signals: String,
}

/// Errors as responses: a request for something the store lacks is 404, anything else 500.
struct AppError(anyhow::Error);

impl<E: Into<anyhow::Error>> From<E> for AppError {
    fn from(error: E) -> Self {
        Self(error.into())
    }
}

impl IntoResponse for AppError {
    fn into_response(self) -> Response {
        if let Some(not_found) = self.0.downcast_ref::<NotFound>() {
            return (StatusCode::NOT_FOUND, not_found.to_string()).into_response();
        }
        tracing::error!(error = format!("{:#}", self.0), "request failed");
        (StatusCode::INTERNAL_SERVER_ERROR, format!("{:#}", self.0)).into_response()
    }
}

/// Resolve the episodes a request asks for, and build or reuse their recording.
async fn recording_for(
    state: &AppState,
    params: RecordingParams,
) -> Result<(Episodes, String), AppError> {
    let store = state.store.clone();
    let result = tokio::task::spawn_blocking(move || -> Result<(Episodes, String)> {
        let connection = store.connect()?;
        let episodes = recordings::resolve_episodes(
            &connection,
            &params.real,
            &params.sim,
            &params.experiment,
        )?;
        let signals: Vec<String> = params
            .signals
            .split(',')
            .filter(|signal| !signal.is_empty())
            .map(str::to_string)
            .collect();
        let key = recordings::ensure_recording(&store, &connection, &episodes, &signals)?;
        Ok((episodes, key))
    })
    .await??;
    Ok(result)
}

async fn open_recording(
    State(state): State<AppState>,
    Query(params): Query<RecordingParams>,
) -> Result<Response, AppError> {
    let (_, key) = recording_for(&state, params).await?;
    Ok(Redirect::to(&state.links.viewer_url(&key)).into_response())
}

async fn describe_recording(
    State(state): State<AppState>,
    Query(params): Query<RecordingParams>,
) -> Result<Response, AppError> {
    let (episodes, key) = recording_for(&state, params).await?;
    Ok(Json(json!({
        "key": key,
        "episodes": episodes,
        "recording_url": state.links.recording_url(&key),
        "viewer_url": state.links.viewer_url(&key),
    }))
    .into_response())
}

fn is_key(key: &str) -> bool {
    key.len() == 32
        && key
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
}

async fn recording_file(
    State(state): State<AppState>,
    Path(file): Path<String>,
) -> Result<Response, AppError> {
    let unknown = || (StatusCode::NOT_FOUND, "Unknown recording").into_response();
    let Some(key) = file.strip_suffix(".rrd").filter(|key| is_key(key)) else {
        return Ok(unknown());
    };
    let Some(object) = state.store.get(&recordings::recording_path(key)).await? else {
        return Ok(unknown());
    };
    let body = Body::from_stream(object.into_stream().map_err(std::io::Error::other));
    Ok((
        [
            (header::CONTENT_TYPE, "application/octet-stream"),
            // The viewer is served from another origin, so it needs CORS to fetch a recording
            (header::ACCESS_CONTROL_ALLOW_ORIGIN, "*"),
        ],
        body,
    )
        .into_response())
}

fn app(state: AppState) -> Router {
    Router::new()
        .route("/open", get(open_recording))
        .route("/api/recordings", get(describe_recording))
        .route("/recordings/{file}", get(recording_file))
        .route("/healthz", get(|| async { "ok" }))
        .with_state(state)
}

/// Delete cached recordings written more than RECORDING_CACHE_DAYS ago, at start and then hourly;
/// a deleted recording is rebuilt the next time it is opened.
async fn expire_recordings(store: Arc<Store>) {
    let keep_days: u64 = env::var("RECORDING_CACHE_DAYS")
        .ok()
        .and_then(|days| days.parse().ok())
        .unwrap_or(30);
    let keep = Duration::from_secs(keep_days * 24 * 60 * 60);
    let mut interval = tokio::time::interval(Duration::from_secs(60 * 60));
    loop {
        interval.tick().await;
        let cutoff = SystemTime::now() - keep;
        match store.delete_older_than(RECORDINGS_FOLDER, cutoff).await {
            Ok(0) => {}
            Ok(count) => tracing::info!(count, keep_days, "Deleted expired cached recordings"),
            Err(error) => tracing::warn!(error = format!("{error:#}"), "Recording expiry failed"),
        }
    }
}

#[tokio::main]
async fn main() -> Result<()> {
    tracing_subscriber::fmt()
        .with_env_filter(
            EnvFilter::try_from_default_env().unwrap_or_else(|_| EnvFilter::new("info")),
        )
        .init();

    // Used while building the image, so the container needs no network to load extensions
    if env::args().any(|argument| argument == "--install-extensions") {
        return store::install_extensions();
    }

    let state = AppState {
        store: Arc::new(Store::open(
            StoreConfig::from_env(),
            tokio::runtime::Handle::current(),
        )?),
        links: Arc::new(Links::from_env()),
    };
    tokio::spawn(expire_recordings(state.store.clone()));
    let address = env::var("BIND_ADDRESS").unwrap_or_else(|_| "0.0.0.0:8090".to_string());
    let listener = tokio::net::TcpListener::bind(&address).await?;
    tracing::info!(%address, "Rerun exporter listening");
    axum::serve(listener, app(state))
        .with_graceful_shutdown(async {
            let _ = tokio::signal::ctrl_c().await;
        })
        .await?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use axum::http::Request;
    use http_body_util::BodyExt;
    use tower::ServiceExt;

    use super::*;
    use crate::test_store::ToyStore;

    async fn get_response(router: &Router, uri: &str) -> (StatusCode, Vec<u8>, Response<()>) {
        let response = router
            .clone()
            .oneshot(Request::get(uri).body(Body::empty()).unwrap())
            .await
            .unwrap();
        let (parts, body) = response.into_parts();
        let bytes = body.collect().await.unwrap().to_bytes().to_vec();
        (parts.status, bytes, Response::from_parts(parts, ()))
    }

    fn router(toy: &ToyStore) -> Router {
        let store = Store::open(
            StoreConfig::local(toy.folder.path()),
            tokio::runtime::Handle::current(),
        )
        .unwrap();
        app(AppState {
            store: Arc::new(store),
            links: Arc::new(Links {
                exporter_url: "http://exporter".to_string(),
                viewer_url: "http://viewer".to_string(),
            }),
        })
    }

    #[test]
    fn viewer_url_encodes_the_recording_url() {
        let links = Links {
            exporter_url: "http://localhost:8090/".to_string(),
            viewer_url: "http://localhost:9090".to_string(),
        };
        assert_eq!(
            links.viewer_url("ab"),
            "http://localhost:9090/?url=http%3A%2F%2Flocalhost%3A8090%2Frecordings%2Fab.rrd"
        );
    }

    #[tokio::test(flavor = "multi_thread")]
    async fn builds_caches_and_serves_a_recording() {
        let toy = ToyStore::on_runtime(tokio::runtime::Handle::current());
        let router = router(&toy);

        let (status, body, _) = get_response(&router, "/api/recordings?experiment=toy-drone").await;
        assert_eq!(status, StatusCode::OK, "{}", String::from_utf8_lossy(&body));
        let described: serde_json::Value = serde_json::from_slice(&body).unwrap();
        let key = described["key"].as_str().unwrap().to_string();
        assert!(described["episodes"]["sim"].is_string());
        let cached = toy
            .folder
            .path()
            .join(format!("derived/recordings/{key}.rrd"));
        assert!(cached.exists());

        let (status, _, response) = get_response(&router, "/open?experiment=toy-drone").await;
        assert_eq!(status, StatusCode::SEE_OTHER);
        let location = response.headers()[header::LOCATION].to_str().unwrap();
        assert!(location.starts_with("http://viewer/?url=") && location.contains(&key));

        let (status, body, response) =
            get_response(&router, &format!("/recordings/{key}.rrd")).await;
        assert_eq!(status, StatusCode::OK);
        assert_eq!(body, std::fs::read(&cached).unwrap());
        assert_eq!(response.headers()[header::ACCESS_CONTROL_ALLOW_ORIGIN], "*");
    }

    #[tokio::test(flavor = "multi_thread")]
    async fn unknown_inputs_are_not_found() {
        let toy = ToyStore::on_runtime(tokio::runtime::Handle::current());
        let router = router(&toy);
        for uri in [
            "/open?experiment=nope".to_string(),
            "/open?experiment=toy-car&signals=nope".to_string(),
            format!("/recordings/{}.rrd", "0".repeat(32)),
            "/recordings/not-a-key.rrd".to_string(),
        ] {
            assert_eq!(
                get_response(&router, &uri).await.0,
                StatusCode::NOT_FOUND,
                "{uri}"
            );
        }
        assert_eq!(get_response(&router, "/healthz").await.1, b"ok");
    }
}
