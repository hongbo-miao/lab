use axum::extract::Request;
use axum::http::{HeaderValue, header};
use axum::middleware::Next;
use axum::response::Response;

use crate::shared::security::constants::security_headers::SECURITY_HEADERS;
use crate::shared::security::types::content_security_policy_nonce::ContentSecurityPolicyNonce;
use crate::shared::security::utils::create_content_security_policy::create_content_security_policy;

pub async fn add_security_headers(mut request: Request, next: Next) -> Response {
    let nonce = format!("{:032x}", rand::random::<u128>());
    let policy = HeaderValue::from_str(&create_content_security_policy(&nonce))
        .expect("the policy only has visible ASCII characters");
    request
        .extensions_mut()
        .insert(ContentSecurityPolicyNonce(nonce));

    let mut response = next.run(request).await;
    let headers = response.headers_mut();
    headers.insert(header::CONTENT_SECURITY_POLICY, policy);
    for (name, value) in SECURITY_HEADERS {
        headers.insert(name, HeaderValue::from_static(value));
    }
    response
}
