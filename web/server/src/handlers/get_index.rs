use std::sync::Arc;

use axum::extract::{Extension, State};
use axum::http::{HeaderName, header};
use axum::response::{Html, IntoResponse};

use crate::shared::security::types::content_security_policy_nonce::ContentSecurityPolicyNonce;
use crate::shared::traces::utils::get_traceparent::get_traceparent;

pub async fn get_index(
    State(index_html): State<Arc<str>>,
    Extension(ContentSecurityPolicyNonce(nonce)): Extension<ContentSecurityPolicyNonce>,
) -> impl IntoResponse {
    // The browser continues the trace of this request
    let traceparent = get_traceparent();
    let html = index_html
        .replace(
            "<head>",
            &format!(r#"<head><meta name="traceparent" content="{traceparent}">"#),
        )
        .replace("<script", &format!(r#"<script nonce="{nonce}""#))
        .replace(
            r#"<link rel="modulepreload""#,
            &format!(r#"<link nonce="{nonce}" rel="modulepreload""#),
        );
    (
        [
            (header::CACHE_CONTROL, "no-cache".to_owned()),
            (
                HeaderName::from_static("server-timing"),
                format!(r#"traceparent;desc="{traceparent}""#),
            ),
        ],
        Html(html),
    )
}
