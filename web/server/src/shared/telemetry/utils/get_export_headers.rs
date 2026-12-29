use std::collections::HashMap;

use percent_encoding::percent_decode_str;

// https://opentelemetry.io/docs/specs/otel/protocol/exporter/#specifying-headers-via-environment-variables
pub fn get_export_headers(headers: &str) -> HashMap<String, String> {
    headers
        .split(',')
        .filter_map(|header| header.split_once('='))
        .map(|(name, value)| {
            let value = percent_decode_str(value.trim()).decode_utf8_lossy();
            (name.trim().to_owned(), value.into_owned())
        })
        .collect()
}

#[cfg(test)]
#[path = "get_export_headers_test.rs"]
mod tests;
