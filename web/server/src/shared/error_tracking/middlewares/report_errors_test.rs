use axum::http::StatusCode;
use axum::routing::get;
use axum::{Router, middleware};
use axum_test::TestServer;
use sentry::test::with_captured_events;

use crate::shared::error_tracking::middlewares::report_errors::report_errors;

#[test]
fn test_only_server_errors_are_reported() {
    let events = with_captured_events(|| {
        tokio::runtime::Runtime::new().unwrap().block_on(async {
            let app = Router::new()
                .route("/ok", get(|| async { "ok" }))
                .route(
                    "/error",
                    get(|| async { StatusCode::INTERNAL_SERVER_ERROR }),
                )
                .layer(middleware::from_fn(report_errors));
            let server = TestServer::new(app);
            server.get("/ok").await.assert_status_ok();
            server.get("/missing").await.assert_status_not_found();
            server
                .get("/error")
                .add_header("cf-connecting-ip", "203.0.113.1")
                .await
                .assert_status_internal_server_error();
        });
    });

    assert_eq!(events.len(), 1);
    assert_eq!(
        events[0].message.as_deref(),
        Some("500 Internal Server Error")
    );
    assert_eq!(events[0].transaction.as_deref(), Some("GET /error"));
    assert!(!format!("{:?}", events[0]).contains("203.0.113.1"));
}
