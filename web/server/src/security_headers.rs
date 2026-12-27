use axum::extract::Request;
use axum::http::{HeaderName, HeaderValue, header};
use axum::middleware::Next;
use axum::response::Response;

#[derive(Clone)]
pub struct CspNonce(pub String);

const SECURITY_HEADERS: [(HeaderName, &str); 11] = [
    (header::REFERRER_POLICY, "no-referrer"),
    (
        header::STRICT_TRANSPORT_SECURITY,
        "max-age=31536000; includeSubDomains; preload",
    ),
    (header::X_CONTENT_TYPE_OPTIONS, "nosniff"),
    (header::X_DNS_PREFETCH_CONTROL, "off"),
    (header::X_FRAME_OPTIONS, "DENY"),
    (
        HeaderName::from_static("cross-origin-embedder-policy"),
        "credentialless",
    ),
    (
        HeaderName::from_static("cross-origin-opener-policy"),
        "same-origin",
    ),
    (
        HeaderName::from_static("cross-origin-resource-policy"),
        "same-origin",
    ),
    (
        HeaderName::from_static("nel"),
        r#"{"report_to":"default","max_age":31536000,"include_subdomains":true}"#,
    ),
    (
        HeaderName::from_static("report-to"),
        r#"{"group":"default","max_age":31536000,"include_subdomains":true,"endpoints":[{"url":"https://hongbomiao.report-uri.com/a/d/g","priority":1}]}"#,
    ),
    (
        HeaderName::from_static("x-permitted-cross-domain-policies"),
        "none",
    ),
];

fn content_security_policy(nonce: &str) -> String {
    [
        "base-uri 'none'",
        // Google Analytics, PostHog and Sentry
        "connect-src 'self' https://analytics.google.com https://o379185.ingest.sentry.io https://stats.g.doubleclick.net https://us-assets.i.posthog.com https://us.i.posthog.com https://www.google-analytics.com",
        "default-src 'none'",
        "font-src 'self' data: https://fonts.gstatic.com",
        "form-action 'none'",
        "frame-ancestors 'none'",
        "frame-src https://bid.g.doubleclick.net",
        "img-src 'self' data: https://googleads.g.doubleclick.net https://hongbomiao.com https://ssl.gstatic.com https://stats.g.doubleclick.net https://www.google-analytics.com https://www.google.com https://www.googletagmanager.com",
        "manifest-src 'self'",
        "media-src 'self'",
        "object-src 'none'",
        "report-uri https://hongbomiao.report-uri.com/r/d/csp/enforce",
        "sandbox allow-popups allow-same-origin allow-scripts",
        &format!("script-src 'nonce-{nonce}' 'strict-dynamic'"),
        "style-src 'self' https://fonts.googleapis.com https://tagmanager.google.com",
        "upgrade-insecure-requests",
        // PostHog session replay
        "worker-src blob:",
    ]
    .join("; ")
}

pub async fn add_security_headers(mut request: Request, next: Next) -> Response {
    let nonce = format!("{:032x}", rand::random::<u128>());
    let policy = HeaderValue::from_str(&content_security_policy(&nonce))
        .expect("the policy only has visible ASCII characters");
    request.extensions_mut().insert(CspNonce(nonce));

    let mut response = next.run(request).await;
    let headers = response.headers_mut();
    headers.insert(header::CONTENT_SECURITY_POLICY, policy);
    for (name, value) in SECURITY_HEADERS {
        headers.insert(name, HeaderValue::from_static(value));
    }
    response
}
