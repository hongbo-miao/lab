use axum::http::StatusCode;
use axum::routing::get;
use axum::{Router, middleware};
use axum_test::TestServer;
use opentelemetry::trace::{SpanId, Status, TraceId, TracerProvider};
use opentelemetry_appender_tracing::layer::OpenTelemetryTracingBridge;
use opentelemetry_sdk::logs::{InMemoryLogExporter, SdkLoggerProvider};
use opentelemetry_sdk::trace::{InMemorySpanExporter, SdkTracerProvider};
use tracing::Dispatch;
use tracing::subscriber::NoSubscriber;
use tracing_subscriber::prelude::*;

use crate::shared::traces::middlewares::trace_request::trace_request;

#[tokio::test]
async fn test_requests_are_traced_and_logged_without_visitor_details() {
    let span_exporter = InMemorySpanExporter::default();
    let tracer_provider = SdkTracerProvider::builder()
        .with_simple_exporter(span_exporter.clone())
        .build();
    let log_exporter = InMemoryLogExporter::default();
    let logger_provider = SdkLoggerProvider::builder()
        .with_simple_exporter(log_exporter.clone())
        .build();
    // With only one subscriber, tracing may turn off a log for all threads when a test without one logs first
    let _other_subscriber = Dispatch::new(NoSubscriber::default());
    let _guard = tracing_subscriber::registry()
        .with(OpenTelemetryTracingBridge::new(&logger_provider))
        .set_default();
    let app = Router::new()
        .route("/ok", get(|| async { "ok" }))
        .route(
            "/error",
            get(|| async { StatusCode::INTERNAL_SERVER_ERROR }),
        )
        .layer(middleware::from_fn_with_state(
            tracer_provider.tracer("test"),
            trace_request,
        ));
    let server = TestServer::new(app);
    server
        .get("/ok?email=visitor@example.com")
        .add_header("cf-connecting-ip", "203.0.113.1")
        .add_header(
            "traceparent",
            "00-0af7651916cd43dd8448eb211c80319c-b7ad6b7169203331-01",
        )
        .await;
    server.get("/error").await;

    let spans = span_exporter.get_finished_spans().unwrap();
    assert_eq!(spans.len(), 2);
    assert_eq!(spans[0].name, "GET /ok");
    assert_eq!(
        spans[0].span_context.trace_id(),
        TraceId::from_hex("0af7651916cd43dd8448eb211c80319c").unwrap()
    );
    assert_eq!(
        spans[0].parent_span_id,
        SpanId::from_hex("b7ad6b7169203331").unwrap()
    );
    assert_eq!(spans[0].status, Status::Unset);
    assert_eq!(spans[1].status, Status::error(""));

    let logs = log_exporter.get_emitted_logs().unwrap();
    let severities: Vec<_> = logs
        .iter()
        .map(|log| log.record.severity_text().unwrap())
        .collect();
    assert_eq!(severities, ["INFO", "ERROR"]);
    for (span, log) in spans.iter().zip(&logs) {
        let trace_context = log.record.trace_context().unwrap();
        assert_eq!(trace_context.trace_id, span.span_context.trace_id());
        assert_eq!(trace_context.span_id, span.span_context.span_id());
    }
    let output = format!("{spans:?} {logs:?}");
    assert!(!output.contains("203.0.113.1"));
    assert!(!output.contains("visitor@example.com"));
}
