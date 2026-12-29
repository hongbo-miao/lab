use anyhow::Result;
use opentelemetry_otlp::SpanExporter;
use opentelemetry_sdk::Resource;
use opentelemetry_sdk::trace::SdkTracerProvider;

use crate::shared::telemetry::utils::is_export_enabled::is_export_enabled;

pub fn create_tracer_provider(resource: Resource) -> Result<SdkTracerProvider> {
    let mut builder = SdkTracerProvider::builder().with_resource(resource);
    if is_export_enabled() {
        builder = builder.with_batch_exporter(SpanExporter::builder().with_http().build()?);
    }
    Ok(builder.build())
}
