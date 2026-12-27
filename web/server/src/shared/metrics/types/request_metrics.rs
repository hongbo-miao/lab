use opentelemetry::metrics::{Counter, Histogram, MeterProvider};
use opentelemetry_sdk::metrics::SdkMeterProvider;

// https://opentelemetry.io/docs/specs/semconv/http/http-metrics/
const DURATION_BUCKETS: [f64; 14] = [
    0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0,
];

#[derive(Clone)]
pub struct RequestMetrics {
    pub request_duration: Histogram<f64>,
    pub response_size: Histogram<u64>,
    pub page_views: Counter<u64>,
}

impl RequestMetrics {
    pub fn new(meter_provider: &SdkMeterProvider) -> Self {
        let meter = meter_provider.meter("web-server");
        Self {
            request_duration: meter
                .f64_histogram("http.server.request.duration")
                .with_unit("s")
                .with_boundaries(DURATION_BUCKETS.to_vec())
                .build(),
            // Only the sum is used, so no buckets
            response_size: meter
                .u64_histogram("http.server.response.body.size")
                .with_unit("By")
                .with_boundaries(Vec::new())
                .build(),
            page_views: meter.u64_counter("page.views").build(),
        }
    }
}
