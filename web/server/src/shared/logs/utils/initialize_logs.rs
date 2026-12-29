use opentelemetry_appender_tracing::layer::OpenTelemetryTracingBridge;
use opentelemetry_sdk::logs::SdkLoggerProvider;
use tracing::Level;
use tracing_subscriber::filter::{LevelFilter, Targets};
use tracing_subscriber::prelude::*;

pub fn initialize_logs(logger_provider: &SdkLoggerProvider) {
    // Only the logs of this crate, because the exporter logs too and would feed itself
    let exported = Targets::new().with_target(env!("CARGO_CRATE_NAME"), Level::INFO);
    tracing_subscriber::registry()
        .with(tracing_subscriber::fmt::layer().with_filter(LevelFilter::INFO))
        .with(OpenTelemetryTracingBridge::new(logger_provider).with_filter(exported))
        .init();
}
