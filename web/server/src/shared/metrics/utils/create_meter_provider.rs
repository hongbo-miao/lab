use anyhow::Result;
use opentelemetry_otlp::MetricExporter;
use opentelemetry_sdk::Resource;
use opentelemetry_sdk::metrics::SdkMeterProvider;

use crate::shared::telemetry::utils::is_export_enabled::is_export_enabled;

pub fn create_meter_provider(resource: Resource) -> Result<SdkMeterProvider> {
    let mut builder = SdkMeterProvider::builder().with_resource(resource);
    if is_export_enabled() {
        builder = builder.with_periodic_exporter(MetricExporter::builder().with_http().build()?);
    }
    Ok(builder.build())
}
