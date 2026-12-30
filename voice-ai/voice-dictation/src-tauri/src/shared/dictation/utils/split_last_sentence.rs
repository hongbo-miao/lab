use unicode_segmentation::UnicodeSegmentation;

/// The text before the last sentence, and the last sentence.
pub fn split_last_sentence(text: &str) -> (&str, &str) {
    let text = text.trim_end();
    let last_length = text.split_sentence_bounds().last().map_or(0, str::len);
    let (start, last) = text.split_at(text.len() - last_length);
    (start.trim_end(), last)
}

#[cfg(test)]
#[path = "split_last_sentence_test.rs"]
mod tests;
