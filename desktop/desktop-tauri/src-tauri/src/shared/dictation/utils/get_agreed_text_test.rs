use super::get_agreed_text;

#[test]
fn keeps_the_words_that_did_not_change() {
    assert_eq!(
        get_agreed_text("Send the report two", "Send the report to Anna"),
        "Send the report"
    );
}

#[test]
fn drops_a_full_stop_that_came_too_early() {
    assert_eq!(
        get_agreed_text("Send the report.", "Send the report to Anna."),
        "Send the report"
    );
}

#[test]
fn works_without_spaces_between_words() {
    assert_eq!(get_agreed_text("我们明天见", "我们明年见面"), "我们明");
}

#[test]
fn is_empty_for_the_first_transcript() {
    assert_eq!(get_agreed_text("", "Send the report"), "");
}
