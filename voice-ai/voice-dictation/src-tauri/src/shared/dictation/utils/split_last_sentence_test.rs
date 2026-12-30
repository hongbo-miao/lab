use super::split_last_sentence;

#[test]
fn splits_before_the_last_sentence() {
    assert_eq!(
        split_last_sentence("The build is done. It took 3.5 minutes. Let's meet on Tuesday."),
        (
            "The build is done. It took 3.5 minutes.",
            "Let's meet on Tuesday."
        )
    );
}

#[test]
fn splits_chinese() {
    assert_eq!(
        split_last_sentence("今天很好。明天见。"),
        ("今天很好。", "明天见。")
    );
}

#[test]
fn keeps_a_single_sentence() {
    assert_eq!(
        split_last_sentence("Let's meet on Tuesday."),
        ("", "Let's meet on Tuesday.")
    );
    assert_eq!(split_last_sentence(""), ("", ""));
}
