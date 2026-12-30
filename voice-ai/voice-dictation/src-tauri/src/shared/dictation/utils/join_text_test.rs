use super::join_text;

#[test]
fn adds_a_space_between_sentences() {
    assert_eq!(
        join_text("The build is done.", "Send the report to David."),
        "The build is done. Send the report to David."
    );
}

#[test]
fn adds_no_space_next_to_chinese() {
    assert_eq!(join_text("今天很好。", "明天见。"), "今天很好。明天见。");
    assert_eq!(join_text("价格是100", "元。"), "价格是100元。");
}

#[test]
fn keeps_a_single_part() {
    assert_eq!(join_text("", "Hello."), "Hello.");
    assert_eq!(join_text("Hello.", ""), "Hello.");
}
