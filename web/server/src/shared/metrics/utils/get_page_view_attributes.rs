use axum::http::{HeaderMap, header};
use opentelemetry::KeyValue;

use crate::shared::metrics::utils::get_header_value::get_header_value;

// Set by Cloudflare, XX means unknown
fn country(headers: &HeaderMap) -> String {
    let country = get_header_value(headers, "cf-ipcountry");
    if country.len() == 2 && country.bytes().all(|byte| byte.is_ascii_uppercase()) {
        country.to_owned()
    } else {
        "XX".to_owned()
    }
}

fn is_browser(user_agent: &str) -> bool {
    user_agent.starts_with("mozilla/")
        && !["bot", "crawl", "spider", "headless", "preview", "http"]
            .iter()
            .any(|word| user_agent.contains(word))
}

fn find_name(user_agent: &str, names: &[(&str, &'static str)]) -> &'static str {
    names
        .iter()
        .find(|(word, _)| user_agent.contains(word))
        .map_or("Other", |(_, name)| name)
}

// The order matters, an Android phone also says Linux
fn device(user_agent: &str) -> &'static str {
    find_name(
        user_agent,
        &[
            ("iphone", "iPhone"),
            ("ipad", "iPad"),
            ("android", "Android"),
            ("macintosh", "Mac"),
            ("windows", "Windows"),
            ("linux", "Linux"),
        ],
    )
}

// The order matters, most browsers also say Chrome or Safari
fn browser(user_agent: &str) -> &'static str {
    find_name(
        user_agent,
        &[
            ("edg", "Edge"),
            ("opr/", "Opera"),
            ("samsungbrowser", "Samsung Internet"),
            ("firefox", "Firefox"),
            ("fxios", "Firefox"),
            ("chrome", "Chrome"),
            ("crios", "Chrome"),
            ("safari", "Safari"),
        ],
    )
}

pub fn get_page_view_attributes(headers: &HeaderMap) -> Vec<KeyValue> {
    let user_agent = get_header_value(headers, header::USER_AGENT.as_str()).to_lowercase();
    let country = KeyValue::new("geo.country.iso_code", country(headers));
    if !is_browser(&user_agent) {
        return vec![country, KeyValue::new("visitor.type", "bot")];
    }
    vec![
        country,
        KeyValue::new("visitor.type", "human"),
        KeyValue::new("visitor.device", device(&user_agent)),
        KeyValue::new("visitor.browser", browser(&user_agent)),
    ]
}
