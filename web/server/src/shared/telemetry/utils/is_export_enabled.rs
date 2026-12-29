// The exporters read their endpoint and headers from the OTEL_EXPORTER_OTLP_* environment variables
pub fn is_export_enabled() -> bool {
    std::env::var("OTEL_EXPORTER_OTLP_ENDPOINT").is_ok_and(|endpoint| !endpoint.is_empty())
}
