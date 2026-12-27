use std::time::Instant;

use axum::body::HttpBody;
use axum::extract::{MatchedPath, Request, State};
use axum::http::{Method, StatusCode, header};
use axum::middleware::Next;
use axum::response::Response;
use opentelemetry::KeyValue;

use crate::shared::metrics::types::request_metrics::RequestMetrics;
use crate::shared::metrics::utils::get_header_value::get_header_value;
use crate::shared::metrics::utils::get_page_view_attributes::get_page_view_attributes;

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
        .then(|| get_page_view_attributes(request.headers()));

    let response = next.run(request).await;
    if let Some(attributes) = page_view
        && response.status() == StatusCode::OK
    {
        metrics.page_views.add(1, &attributes);
    }
    let size = get_header_value(response.headers(), header::CONTENT_LENGTH.as_str())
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
