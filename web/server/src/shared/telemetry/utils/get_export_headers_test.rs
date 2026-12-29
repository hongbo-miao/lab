use std::collections::HashMap;

use super::get_export_headers;

#[test]
fn test_headers_are_decoded() {
    let headers = get_export_headers("Authorization=Basic%20test==, X-Scope-OrgID=1");
    assert_eq!(
        headers,
        HashMap::from([
            ("Authorization".to_owned(), "Basic test==".to_owned()),
            ("X-Scope-OrgID".to_owned(), "1".to_owned()),
        ])
    );
}

#[test]
fn test_no_headers() {
    assert!(get_export_headers("").is_empty());
}
