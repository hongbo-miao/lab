use anyhow::Result;
use opentelemetry::KeyValue;
use opentelemetry_otlp::MetricExporter;
use opentelemetry_sdk::Resource;
use opentelemetry_sdk::metrics::SdkMeterProvider;

// The exporter reads its endpoint and headers from the OTEL_EXPORTER_OTLP_* environment variables
pub fn create_meter_provider() -> Result<SdkMeterProvider> {
    let mut resource = Resource::builder()
        .with_service_name("hongbomiao-com-web-server")
        .with_attribute(KeyValue::new(
            "service.instance.id",
            format!("{:032x}", rand::random::<u128>()),
        ));
    if let Ok(commit) = std::env::var("RENDER_GIT_COMMIT") {
        resource = resource.with_attribute(KeyValue::new("service.version", commit));
    }
    let mut builder = SdkMeterProvider::builder().with_resource(resource.build());
    if std::env::var("OTEL_EXPORTER_OTLP_ENDPOINT").is_ok_and(|endpoint| !endpoint.is_empty()) {
        builder = builder.with_periodic_exporter(MetricExporter::builder().with_http().build()?);
    }
    Ok(builder.build())
}
