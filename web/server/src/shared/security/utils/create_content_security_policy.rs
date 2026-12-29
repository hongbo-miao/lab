pub fn create_content_security_policy(nonce: &str) -> String {
    [
        "base-uri 'none'",
        // Grafana Faro, PostHog and Sentry
        "connect-src 'self' https://faro-collector-prod-us-west-0.grafana.net https://o379185.ingest.sentry.io https://us-assets.i.posthog.com https://us.i.posthog.com",
        "default-src 'none'",
        "font-src 'self' data:",
        "form-action 'none'",
        "frame-ancestors 'none'",
        "img-src 'self' data: https://hongbomiao.com",
        "manifest-src 'self'",
        "media-src 'self'",
        "object-src 'none'",
        "report-uri https://hongbomiao.report-uri.com/r/d/csp/enforce",
        "sandbox allow-popups allow-same-origin allow-scripts",
        &format!("script-src 'nonce-{nonce}' 'strict-dynamic'"),
        "style-src 'self'",
        "upgrade-insecure-requests",
        // PostHog session replay
        "worker-src blob:",
    ]
    .join("; ")
}
