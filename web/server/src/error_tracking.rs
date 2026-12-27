use std::sync::Arc;

use axum::extract::Request;
use axum::middleware::Next;
use axum::response::Response;
use sentry::{ClientInitGuard, ClientOptions, Hub, Level, SentryFutureExt};

const SENTRY_DSN: &str =
    "https://2173c827a3301dbb673eb2685f5a5b3d@o379185.ingest.us.sentry.io/4512672539934720";

// Only on Render, so local runs and tests do not report errors
pub fn init() -> Option<ClientInitGuard> {
    let commit = std::env::var("RENDER_GIT_COMMIT").ok()?;
    let guard = sentry::init(ClientOptions::new().dsn(SENTRY_DSN).release(commit));
    add_panic_location();
    Some(guard)
}

// The release binary has no symbols, so the stack trace alone does not show where it panicked
fn add_panic_location() {
    let next = std::panic::take_hook();
    std::panic::set_hook(Box::new(move |info| {
        if let Some(location) = info.location() {
            sentry::configure_scope(|scope| scope.set_tag("panic.location", location));
        }
        next(info);
    }));
}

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
