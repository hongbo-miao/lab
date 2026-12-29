use std::path::Path;
use std::sync::Arc;

use anyhow::{Context, Result};
use axum::http::{HeaderValue, header};
use axum::response::{Redirect, Response};
use axum::routing::get;
use axum::{Router, middleware};
use opentelemetry_sdk::trace::SdkTracer;
use tower_http::services::ServeDir;

use crate::handlers::get_health::get_health;
use crate::handlers::get_index::get_index;
use crate::shared::error_tracking::middlewares::report_errors::report_errors;
use crate::shared::metrics::middlewares::record_request::record_request;
use crate::shared::metrics::types::request_metrics::RequestMetrics;
use crate::shared::security::middlewares::add_security_headers::add_security_headers;
use crate::shared::traces::middlewares::trace_request::trace_request;

const ONE_DAY: HeaderValue = HeaderValue::from_static("public, max-age=86400");
const ONE_YEAR: HeaderValue = HeaderValue::from_static("public, max-age=31536000, immutable");

fn cache(max_age: HeaderValue) -> impl Fn(Response) -> std::future::Ready<Response> + Clone {
    move |mut response| {
        if response.status().is_success() {
            response
                .headers_mut()
                .insert(header::CACHE_CONTROL, max_age.clone());
        }
        std::future::ready(response)
    }
}

pub fn create_app(
    public_path: &Path,
    request_metrics: RequestMetrics,
    tracer: SdkTracer,
) -> Result<Router> {
    let index_path = public_path.join("index.html");
    let index_html = std::fs::read_to_string(&index_path)
        .with_context(|| format!("Failed to read {}", index_path.display()))?;
    let files = ServeDir::new(public_path)
        .append_index_html_on_directories(false)
        .fallback(get(|| async { Redirect::to("/") }));

    // File names in assets contain a hash
    let assets = Router::new()
        .route_service("/assets/{*path}", files.clone())
        .layer(middleware::map_response(cache(ONE_YEAR)));
    let app = Router::new()
        .route("/", get(get_index))
        .merge(assets)
        .fallback_service(
            Router::new()
                .fallback_service(files)
                .layer(middleware::map_response(cache(ONE_DAY))),
        )
        .layer(middleware::from_fn_with_state(
            request_metrics,
            record_request,
        ))
        .layer(middleware::from_fn_with_state(tracer, trace_request))
        // Added after the layers above, so health checks are not counted, traced or logged
        .route("/health", get(get_health))
        .layer(middleware::from_fn(add_security_headers))
        .layer(middleware::from_fn(report_errors))
        .with_state(Arc::from(index_html));
    Ok(app)
}

#[cfg(test)]
#[path = "app_test.rs"]
mod tests;
