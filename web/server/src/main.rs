#![deny(dead_code)]
#![deny(unreachable_code)]
#![forbid(unsafe_code)]
#![forbid(unused_must_use)]

mod app;
mod handlers;
mod shared;

use std::path::Path;

use anyhow::{Context, Result};
use tokio::net::TcpListener;
use tokio::signal::unix::{SignalKind, signal};
use tracing::info;

use crate::shared::error_tracking::utils::initialize_sentry::initialize_sentry;
use crate::shared::metrics::types::request_metrics::RequestMetrics;
use crate::shared::metrics::utils::create_meter_provider::create_meter_provider;
use crate::shared::metrics::utils::observe_process::observe_process;

#[tokio::main]
async fn main() -> Result<()> {
    tracing_subscriber::fmt().init();
    let _sentry = initialize_sentry();
    run().await.inspect_err(|error| {
        sentry::integrations::anyhow::capture_anyhow(error);
    })
}

async fn run() -> Result<()> {
    let port: u16 = match std::env::var("PORT") {
        Ok(port) => port.parse().context("PORT must be a valid port number")?,
        Err(_) => 58136,
    };
    let meter_provider = create_meter_provider()?;
    observe_process(&meter_provider);
    let request_metrics = RequestMetrics::new(&meter_provider);
    let app = app::create_app(Path::new("public"), request_metrics)?;

    let listener = TcpListener::bind(("0.0.0.0", port)).await?;
    info!("Listening on {}", listener.local_addr()?);
    let mut terminate = signal(SignalKind::terminate())?;
    axum::serve(listener, app)
        .with_graceful_shutdown(async move {
            tokio::select! {
                _ = terminate.recv() => {}
                _ = tokio::signal::ctrl_c() => {}
            }
        })
        .await?;
    // Send the last metrics before exiting
    meter_provider.shutdown()?;
    Ok(())
}
