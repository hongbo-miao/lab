use super::strip_last_words;

#[test]
fn strips_words_with_other_case_and_punctuation() {
    assert_eq!(
        strip_last_words(
            "The build is done. On Wednesday, we trained the team.",
            "on Wednesday we trained the team"
        ),
        Some("The build is done.")
    );
}

#[test]
fn strips_words_without_spaces() {
    assert_eq!(
        strip_last_words("今天开会。明天出发。", "明天出发"),
        Some("今天开会。")
    );
}

#[test]
fn keeps_other_words() {
    assert_eq!(strip_last_words("We start today.", "day."), None);
    assert_eq!(strip_last_words("We start today.", ""), None);
}
