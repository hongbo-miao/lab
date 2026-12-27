use axum::http::{HeaderName, header};

pub const SECURITY_HEADERS: [(HeaderName, &str); 11] = [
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
