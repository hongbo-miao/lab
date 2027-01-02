use anyhow::Result;
use pyroscope::backend::{BackendConfig, PprofConfig, pprof_backend};
use pyroscope::pyroscope::{PyroscopeAgent, PyroscopeAgentBuilder, PyroscopeAgentRunning};

use crate::shared::telemetry::constants::git_commit::GIT_COMMIT;
use crate::shared::telemetry::constants::service_name::SERVICE_NAME;
use crate::shared::telemetry::utils::get_export_headers::get_export_headers;

const SAMPLE_RATE_HZ: u32 = 100;

pub fn start_profiler() -> Result<Option<PyroscopeAgent<PyroscopeAgentRunning>>> {
    let Ok(url) = std::env::var("PYROSCOPE_SERVER_ADDRESS") else {
        return Ok(None);
    };
    let mut builder = PyroscopeAgentBuilder::new(
        url,
        SERVICE_NAME,
        SAMPLE_RATE_HZ,
        env!("CARGO_PKG_NAME"),
        env!("CARGO_PKG_VERSION"),
        pprof_backend(
            PprofConfig {
                sample_rate: SAMPLE_RATE_HZ,
            },
            BackendConfig::default(),
        ),
    );
    // Grafana Cloud accepts the same credentials for profiles as for metrics, traces and logs
    if let Ok(headers) = std::env::var("OTEL_EXPORTER_OTLP_HEADERS") {
        builder = builder.http_headers(get_export_headers(&headers));
    }
    if let Some(commit) = GIT_COMMIT {
        builder = builder.tags(vec![("service_version", commit)]);
    }
    Ok(Some(builder.build()?.start()?))
}
