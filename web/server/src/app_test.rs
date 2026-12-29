use std::path::Path;

use axum_test::TestServer;
use opentelemetry::trace::TracerProvider;
use opentelemetry_sdk::metrics::data::{AggregatedMetrics, MetricData, ResourceMetrics};
use opentelemetry_sdk::metrics::{InMemoryMetricExporter, SdkMeterProvider};
use opentelemetry_sdk::trace::SdkTracerProvider;

use crate::app::create_app;
use crate::shared::metrics::types::request_metrics::RequestMetrics;

fn create_server(meter_provider: &SdkMeterProvider) -> TestServer {
    let public_path = std::env::temp_dir().join(format!("web-server-{:x}", rand::random::<u64>()));
    std::fs::create_dir_all(public_path.join("assets")).unwrap();
    std::fs::write(
        public_path.join("index.html"),
        r#"<head><script src="/assets/index.js"></script><link rel="modulepreload" href="/assets/a.js">"#,
    )
    .unwrap();
    std::fs::write(public_path.join("robots.txt"), "User-agent: *").unwrap();
    std::fs::write(public_path.join("assets/index.js"), "").unwrap();
    let request_metrics = RequestMetrics::new(meter_provider);
    let tracer = SdkTracerProvider::default().tracer("test");
    TestServer::new(create_app(Path::new(&public_path), request_metrics, tracer).unwrap())
}

#[tokio::test]
async fn test_index_has_nonce_of_content_security_policy() {
    let server = create_server(&SdkMeterProvider::default());

    let response = server.get("/").await;
    response.assert_status_ok();
    let policy = response.header("content-security-policy");
    let policy = policy.to_str().unwrap();
    let nonce = policy
        .split_once("'nonce-")
        .and_then(|(_, rest)| rest.split_once('\''))
        .unwrap()
        .0;
    let server_timing = response.header("server-timing");
    let traceparent = server_timing
        .to_str()
        .unwrap()
        .strip_prefix(r#"traceparent;desc=""#)
        .and_then(|rest| rest.strip_suffix('"'))
        .unwrap();
    assert!(!traceparent.contains(&"0".repeat(16)));
    response.assert_text(format!(
        r#"<head><meta name="traceparent" content="{traceparent}"><script nonce="{nonce}" src="/assets/index.js"></script><link nonce="{nonce}" rel="modulepreload" href="/assets/a.js">"#
    ));
    assert!(policy.contains("default-src 'none'"));
    assert!(!policy.contains("unsafe-"));

    let next_response = server.get("/").await;
    assert_ne!(
        next_response.header("content-security-policy"),
        response.header("content-security-policy")
    );
}

#[tokio::test]
async fn test_static_files() {
    let server = create_server(&SdkMeterProvider::default());

    let asset = server.get("/assets/index.js").await;
    asset.assert_status_ok();
    asset.assert_header("cache-control", "public, max-age=31536000, immutable");
    asset.assert_header("x-content-type-options", "nosniff");

    let robots = server.get("/robots.txt").await;
    robots.assert_text("User-agent: *");
    robots.assert_header("cache-control", "public, max-age=86400");
}

#[tokio::test]
async fn test_unknown_path_redirects_to_index() {
    let server = create_server(&SdkMeterProvider::default());

    for path in ["/unknown", "/assets/unknown.js", "/../Cargo.toml"] {
        let response = server.get(path).await;
        response.assert_status_see_other();
        response.assert_header("location", "/");
        assert!(response.maybe_header("cache-control").is_none());
    }
}

fn create_metric_server() -> (TestServer, SdkMeterProvider, InMemoryMetricExporter) {
    let exporter = InMemoryMetricExporter::default();
    let meter_provider = SdkMeterProvider::builder()
        .with_periodic_exporter(exporter.clone())
        .build();
    (create_server(&meter_provider), meter_provider, exporter)
}

fn get_metric<'a>(metrics: &'a [ResourceMetrics], name: &str) -> &'a AggregatedMetrics {
    metrics[0]
        .scope_metrics()
        .flat_map(|scope| scope.metrics())
        .find(|metric| metric.name() == name)
        .unwrap()
        .data()
}

#[tokio::test]
async fn test_requests_are_counted_by_route() {
    let (server, meter_provider, exporter) = create_metric_server();

    for path in ["/", "/assets/index.js", "/unknown", "/health"] {
        server.get(path).await;
    }

    meter_provider.force_flush().unwrap();
    let metrics = exporter.get_finished_metrics().unwrap();
    let AggregatedMetrics::F64(MetricData::Histogram(histogram)) =
        get_metric(&metrics, "http.server.request.duration")
    else {
        panic!("Expected a histogram");
    };
    let mut routes: Vec<String> = histogram
        .data_points()
        .flat_map(|point| point.attributes())
        .filter(|attribute| attribute.key.as_str() == "http.route")
        .map(|attribute| attribute.value.to_string())
        .collect();
    routes.sort();
    assert_eq!(routes, ["/", "/assets/{*path}", "other"]);
}

#[tokio::test]
async fn test_page_views_are_counted_by_visitor() {
    let (server, meter_provider, exporter) = create_metric_server();

    let mac = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Chrome/150.0.0.0 Safari/537.36";
    let iphone = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) Version/26.0 Mobile/15E148 Safari/604.1";
    let windows =
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/150.0.0.0 Safari/537.36 Edg/150.0.0.0";
    let bot = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)";
    for (path, country, user_agent) in [
        ("/", "US", mac),
        ("/", "DE", iphone),
        ("/", "DE", windows),
        ("/", "US", bot),
        ("/", "not a country", "curl/8.0.0"),
        ("/robots.txt", "US", mac),
    ] {
        server
            .get(path)
            .add_header("cf-ipcountry", country)
            .add_header("user-agent", user_agent)
            .await;
    }

    meter_provider.force_flush().unwrap();
    let metrics = exporter.get_finished_metrics().unwrap();
    let AggregatedMetrics::U64(MetricData::Sum(sum)) = get_metric(&metrics, "page.views") else {
        panic!("Expected a sum");
    };
    let mut page_views: Vec<(String, u64)> = sum
        .data_points()
        .map(|point| {
            let mut values: Vec<String> = point
                .attributes()
                .map(|attribute| attribute.value.to_string())
                .collect();
            values.sort_unstable();
            (values.join(" "), point.value())
        })
        .collect();
    page_views.sort();
    assert_eq!(
        page_views,
        [
            ("Chrome Mac US human".to_owned(), 1),
            ("DE Edge Windows human".to_owned(), 1),
            ("DE Safari human iPhone".to_owned(), 1),
            ("US bot".to_owned(), 1),
            ("XX bot".to_owned(), 1),
        ]
    );
}
