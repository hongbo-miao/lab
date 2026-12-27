use std::path::Path;

use axum_test::TestServer;
use opentelemetry_sdk::metrics::data::{AggregatedMetrics, MetricData};
use opentelemetry_sdk::metrics::{InMemoryMetricExporter, SdkMeterProvider};

use crate::app::create_app;
use crate::metrics::create_request_duration;

fn create_server(meter_provider: &SdkMeterProvider) -> TestServer {
    let public_path = std::env::temp_dir().join(format!("web-server-{:x}", rand::random::<u64>()));
    std::fs::create_dir_all(public_path.join("assets")).unwrap();
    std::fs::write(
        public_path.join("index.html"),
        r#"<script src="/assets/index.js"></script>"#,
    )
    .unwrap();
    std::fs::write(public_path.join("robots.txt"), "User-agent: *").unwrap();
    std::fs::write(public_path.join("assets/index.js"), "").unwrap();
    let request_duration = create_request_duration(meter_provider);
    TestServer::new(create_app(Path::new(&public_path), request_duration).unwrap())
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
    response.assert_text(format!(
        r#"<script nonce="{nonce}" src="/assets/index.js"></script>"#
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

#[tokio::test]
async fn test_requests_are_counted_by_route() {
    let exporter = InMemoryMetricExporter::default();
    let meter_provider = SdkMeterProvider::builder()
        .with_periodic_exporter(exporter.clone())
        .build();
    let server = create_server(&meter_provider);

    for path in ["/", "/assets/index.js", "/unknown", "/health"] {
        server.get(path).await;
    }

    meter_provider.force_flush().unwrap();
    let metrics = exporter.get_finished_metrics().unwrap();
    let metric = metrics[0]
        .scope_metrics()
        .next()
        .unwrap()
        .metrics()
        .next()
        .unwrap();
    let AggregatedMetrics::F64(MetricData::Histogram(histogram)) = metric.data() else {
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
