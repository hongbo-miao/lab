use opentelemetry::Context;
use opentelemetry::trace::TraceContextExt;

// https://www.w3.org/TR/trace-context/#traceparent-header
pub fn get_traceparent() -> String {
    let context = Context::current();
    let span = context.span();
    let span_context = span.span_context();
    format!(
        "00-{}-{}-{:02x}",
        span_context.trace_id(),
        span_context.span_id(),
        span_context.trace_flags()
    )
}
