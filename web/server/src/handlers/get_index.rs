use std::sync::Arc;

use axum::extract::{Extension, State};
use axum::http::header;
use axum::response::{Html, IntoResponse};

use crate::shared::security::types::content_security_policy_nonce::ContentSecurityPolicyNonce;

pub async fn get_index(
    State(index_html): State<Arc<str>>,
    Extension(ContentSecurityPolicyNonce(nonce)): Extension<ContentSecurityPolicyNonce>,
) -> impl IntoResponse {
    let html = index_html
        .replace("<script", &format!(r#"<script nonce="{nonce}""#))
        .replace(
            r#"<link rel="modulepreload""#,
            &format!(r#"<link nonce="{nonce}" rel="modulepreload""#),
        );
    ([(header::CACHE_CONTROL, "no-cache")], Html(html))
}
