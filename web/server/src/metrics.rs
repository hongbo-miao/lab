use std::time::{Duration, Instant};

use anyhow::Result;
use axum::body::HttpBody;
use axum::extract::{MatchedPath, Request, State};
use axum::http::{HeaderMap, Method, StatusCode, header};
use axum::middleware::Next;
use axum::response::Response;
use opentelemetry::KeyValue;
use opentelemetry::metrics::{Counter, Histogram, MeterProvider};
use opentelemetry_otlp::MetricExporter;
use opentelemetry_sdk::Resource;
use opentelemetry_sdk::metrics::SdkMeterProvider;
use sysinfo::{ProcessRefreshKind, ProcessesToUpdate, System};

// https://opentelemetry.io/docs/specs/semconv/http/http-metrics/
const DURATION_BUCKETS: [f64; 14] = [
    0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0,
];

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

#[derive(Clone)]
pub struct RequestMetrics {
    request_duration: Histogram<f64>,
    response_size: Histogram<u64>,
    page_views: Counter<u64>,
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

// https://opentelemetry.io/docs/specs/semconv/system/process-metrics/
pub fn observe_process(meter_provider: &SdkMeterProvider) {
    let Ok(pid) = sysinfo::get_current_pid() else {
        return;
    };
    let read_process = move |refresh_kind: ProcessRefreshKind| {
        let mut system = System::new().ok()?;
        system.refresh_processes_specifics(ProcessesToUpdate::Some(&[pid]), false, refresh_kind);
        Some(system)
    };
    let start = Instant::now();
    let meter = meter_provider.meter("web-server");
    meter
        .i64_observable_up_down_counter("process.memory.usage")
        .with_unit("By")
        .with_callback(move |observer| {
            let system = read_process(ProcessRefreshKind::nothing().with_memory());
            if let Some(memory) = system
                .as_ref()
                .and_then(|system| system.process(pid))
                .and_then(|process| i64::try_from(process.memory()).ok())
            {
                observer.observe(memory, &[]);
            }
        })
        .build();
    meter
        .f64_observable_counter("process.cpu.time")
        .with_unit("s")
        .with_callback(move |observer| {
            let system = read_process(ProcessRefreshKind::nothing().with_cpu());
            if let Some(process) = system.as_ref().and_then(|system| system.process(pid)) {
                let cpu_time = Duration::from_millis(process.accumulated_cpu_time());
                observer.observe(cpu_time.as_secs_f64(), &[]);
            }
        })
        .build();
    meter
        .f64_observable_gauge("process.uptime")
        .with_unit("s")
        .with_callback(move |observer| observer.observe(start.elapsed().as_secs_f64(), &[]))
        .build();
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

fn header_value<'a>(headers: &'a HeaderMap, name: &str) -> &'a str {
    headers
        .get(name)
        .and_then(|value| value.to_str().ok())
        .unwrap_or_default()
}

// Set by Cloudflare, XX means unknown
fn country(headers: &HeaderMap) -> String {
    let country = header_value(headers, "cf-ipcountry");
    if country.len() == 2 && country.bytes().all(|byte| byte.is_ascii_uppercase()) {
        country.to_owned()
    } else {
        "XX".to_owned()
    }
}

fn is_browser(user_agent: &str) -> bool {
    user_agent.starts_with("mozilla/")
        && !["bot", "crawl", "spider", "headless", "preview", "http"]
            .iter()
            .any(|word| user_agent.contains(word))
}

fn find_name(user_agent: &str, names: &[(&str, &'static str)]) -> &'static str {
    names
        .iter()
        .find(|(word, _)| user_agent.contains(word))
        .map_or("Other", |(_, name)| name)
}

// The order matters, an Android phone also says Linux
fn device(user_agent: &str) -> &'static str {
    find_name(
        user_agent,
        &[
            ("iphone", "iPhone"),
            ("ipad", "iPad"),
            ("android", "Android"),
            ("macintosh", "Mac"),
            ("windows", "Windows"),
            ("linux", "Linux"),
        ],
    )
}

// The order matters, most browsers also say Chrome or Safari
fn browser(user_agent: &str) -> &'static str {
    find_name(
        user_agent,
        &[
            ("edg", "Edge"),
            ("opr/", "Opera"),
            ("samsungbrowser", "Samsung Internet"),
            ("firefox", "Firefox"),
            ("fxios", "Firefox"),
            ("chrome", "Chrome"),
            ("crios", "Chrome"),
            ("safari", "Safari"),
        ],
    )
}

fn page_view_attributes(headers: &HeaderMap) -> Vec<KeyValue> {
    let user_agent = header_value(headers, header::USER_AGENT.as_str()).to_lowercase();
    let country = KeyValue::new("geo.country.iso_code", country(headers));
    if !is_browser(&user_agent) {
        return vec![country, KeyValue::new("visitor.type", "bot")];
    }
    vec![
        country,
        KeyValue::new("visitor.type", "human"),
        KeyValue::new("visitor.device", device(&user_agent)),
        KeyValue::new("visitor.browser", browser(&user_agent)),
    ]
}

pub async fn record_request(
    State(metrics): State<RequestMetrics>,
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
    let page_view = (request.method() == Method::GET && route == "/")
        .then(|| page_view_attributes(request.headers()));

    let response = next.run(request).await;
    if let Some(attributes) = page_view
        && response.status() == StatusCode::OK
    {
        metrics.page_views.add(1, &attributes);
    }
    let size = header_value(response.headers(), header::CONTENT_LENGTH.as_str())
        .parse()
        .ok()
        .or_else(|| response.body().size_hint().exact());
    if let Some(size) = size {
        metrics
            .response_size
            .record(size, &[KeyValue::new("http.route", route.clone())]);
    }
    metrics.request_duration.record(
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
