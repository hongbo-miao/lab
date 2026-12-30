/// Joins two parts of a text, with a space unless the script has none, such as Chinese.
pub fn join_text(first: &str, second: &str) -> String {
    let has_space = !first.is_empty()
        && !second.is_empty()
        && !first.ends_with(is_written_without_spaces)
        && !second.starts_with(is_written_without_spaces);
    let space = if has_space { " " } else { "" };
    format!("{first}{space}{second}")
}

fn is_written_without_spaces(character: char) -> bool {
    matches!(character, '\u{3000}'..='\u{9fff}' | '\u{ff00}'..='\u{ffef}')
}

#[cfg(test)]
#[path = "join_text_test.rs"]
mod tests;
