use std::time::Instant;

use anyhow::Result;
use axum::extract::{MatchedPath, Request, State};
use axum::http::Method;
use axum::middleware::Next;
use axum::response::Response;
use opentelemetry::KeyValue;
use opentelemetry::metrics::{Histogram, MeterProvider};
use opentelemetry_otlp::MetricExporter;
use opentelemetry_sdk::Resource;
use opentelemetry_sdk::metrics::SdkMeterProvider;

// https://opentelemetry.io/docs/specs/semconv/http/http-metrics/
const DURATION_BUCKETS: [f64; 14] = [
    0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0,
];

// The exporter reads its endpoint and headers from the OTEL_EXPORTER_OTLP_* environment variables
pub fn create_meter_provider() -> Result<SdkMeterProvider> {
    let mut resource = Resource::builder().with_service_name("web-server");
    if let Ok(commit) = std::env::var("RENDER_GIT_COMMIT") {
        resource = resource.with_attribute(KeyValue::new("service.version", commit));
    }
    let mut builder = SdkMeterProvider::builder().with_resource(resource.build());
    if std::env::var("OTEL_EXPORTER_OTLP_ENDPOINT").is_ok_and(|endpoint| !endpoint.is_empty()) {
        builder = builder.with_periodic_exporter(MetricExporter::builder().with_http().build()?);
    }
    Ok(builder.build())
}

pub fn create_request_duration(meter_provider: &SdkMeterProvider) -> Histogram<f64> {
    meter_provider
        .meter("web-server")
        .f64_histogram("http.server.request.duration")
        .with_unit("s")
        .with_boundaries(DURATION_BUCKETS.to_vec())
        .build()
}

fn method_name(method: &Method) -> &'static str {
    match *method {
        Method::GET => "GET",
        Method::HEAD => "HEAD",
        Method::OPTIONS => "OPTIONS",
        Method::POST => "POST",
        _ => "_OTHER",
    }
}

pub async fn record_request(
    State(request_duration): State<Histogram<f64>>,
    request: Request,
    next: Next,
) -> Response {
    let start = Instant::now();
    let method = method_name(request.method());
    // Never use the raw path, bots would create an endless number of series
    let route = request
        .extensions()
        .get::<MatchedPath>()
        .map_or("other", MatchedPath::as_str)
        .to_owned();

    let response = next.run(request).await;
    request_duration.record(
        start.elapsed().as_secs_f64(),
        &[
            KeyValue::new("http.request.method", method),
            KeyValue::new(
                "http.response.status_code",
                i64::from(response.status().as_u16()),
            ),
            KeyValue::new("http.route", route),
        ],
    );
    response
}
