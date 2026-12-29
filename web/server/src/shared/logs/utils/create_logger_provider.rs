use anyhow::Result;
use opentelemetry_otlp::LogExporter;
use opentelemetry_sdk::Resource;
use opentelemetry_sdk::logs::SdkLoggerProvider;

use crate::shared::telemetry::utils::is_export_enabled::is_export_enabled;

pub fn create_logger_provider(resource: Resource) -> Result<SdkLoggerProvider> {
    let mut builder = SdkLoggerProvider::builder().with_resource(resource);
    if is_export_enabled() {
        builder = builder.with_batch_exporter(LogExporter::builder().with_http().build()?);
    }
    Ok(builder.build())
}
