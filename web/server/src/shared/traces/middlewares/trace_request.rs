use std::time::Instant;

use axum::extract::{MatchedPath, Request, State};
use axum::middleware::Next;
use axum::response::Response;
use opentelemetry::propagation::TextMapPropagator;
use opentelemetry::trace::{FutureExt, SpanKind, Status, TraceContextExt, Tracer};
use opentelemetry::{Context, KeyValue};
use opentelemetry_http::HeaderExtractor;
use opentelemetry_sdk::propagation::TraceContextPropagator;
use opentelemetry_sdk::trace::SdkTracer;
use tracing::{error, info};

// Records the method and path, but no query or headers, because they can identify the visitor
pub async fn trace_request(
    State(tracer): State<SdkTracer>,
    request: Request,
    next: Next,
) -> Response {
    let start = Instant::now();
    let method = request.method().to_string();
    let path = request.uri().path().to_owned();
    let route = request
        .extensions()
        .get::<MatchedPath>()
        .map_or("other", MatchedPath::as_str)
        .to_owned();

    // Continues the trace of the caller when it sends a traceparent header
    let parent = TraceContextPropagator::new().extract(&HeaderExtractor(request.headers()));
    // https://opentelemetry.io/docs/specs/semconv/http/http-spans/
    let span = tracer
        .span_builder(format!("{method} {route}"))
        .with_kind(SpanKind::Server)
        .with_attributes([
            KeyValue::new("http.request.method", method.clone()),
            KeyValue::new("http.route", route),
            KeyValue::new("url.path", path.clone()),
        ])
        .start_with_context(&tracer, &parent);
    let context = Context::current_with_span(span);

    let response = next.run(request).with_context(context.clone()).await;
    let status = response.status();
    let span = context.span();
    span.set_attribute(KeyValue::new(
        "http.response.status_code",
        i64::from(status.as_u16()),
    ));

    // Logs written while the context is attached carry the trace ID
    let _guard = context.clone().attach();
    let status_code = status.as_u16();
    let duration_ms = start.elapsed().as_secs_f64() * 1000.0;
    if status.is_server_error() {
        span.set_status(Status::error(""));
        error!("{method} {path} {status_code} {duration_ms:.1}ms");
    } else {
        info!("{method} {path} {status_code} {duration_ms:.1}ms");
    }
    span.end();
    response
}

#[cfg(test)]
#[path = "trace_request_test.rs"]
mod tests;
