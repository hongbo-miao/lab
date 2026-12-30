use unicode_segmentation::UnicodeSegmentation;

/// The text without its last words if they are the given ones, apart from case and punctuation.
pub fn strip_last_words<'a>(text: &'a str, last_words: &str) -> Option<&'a str> {
    let mut words = text.unicode_word_indices().rev();
    let mut start = None;
    for last_word in last_words.unicode_words().rev() {
        let (index, word) = words.next()?;
        if word.to_lowercase() != last_word.to_lowercase() {
            return None;
        }
        start = Some(index);
    }
    Some(text[..start?].trim_end())
}

#[cfg(test)]
#[path = "strip_last_words_test.rs"]
mod tests;
