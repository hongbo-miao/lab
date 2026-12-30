use unicode_segmentation::UnicodeSegmentation;

/// The words that two transcripts of the same speech start with.
pub fn get_agreed_text<'a>(previous: &str, current: &'a str) -> &'a str {
    let length = previous
        .split_word_bounds()
        .zip(current.split_word_bounds())
        .take_while(|(previous, current)| previous == current)
        .map(|(_, current)| current.len())
        .sum();
    current[..length].trim_end()
}

#[cfg(test)]
#[path = "get_agreed_text_test.rs"]
mod tests;
