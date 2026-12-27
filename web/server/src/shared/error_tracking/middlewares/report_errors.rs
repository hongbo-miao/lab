use std::sync::Arc;

use axum::extract::Request;
use axum::middleware::Next;
use axum::response::Response;
use sentry::{Hub, Level, SentryFutureExt};

// Sends the method and path, but no headers, because Cloudflare adds the IP address of the visitor
pub async fn report_errors(request: Request, next: Next) -> Response {
    let hub = Arc::new(Hub::new_from_top(Hub::current()));
    let transaction = format!("{} {}", request.method(), request.uri().path());
    hub.configure_scope(|scope| scope.set_transaction(Some(&transaction)));
    let response = next.run(request).bind_hub(hub.clone()).await;
    if response.status().is_server_error() {
        hub.capture_message(&response.status().to_string(), Level::Error);
    }
    response
}

#[cfg(test)]
#[path = "report_errors_test.rs"]
mod tests;
