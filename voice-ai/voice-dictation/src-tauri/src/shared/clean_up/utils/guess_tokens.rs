const MATCHED_TOKENS: usize = 2;
const MAX_GUESSED_TOKENS: usize = 32;

/// Guesses that the cleaned text goes on like the spoken text. `place` is where
/// the last guess was found, so that a repeated phrase doesn't lead back.
pub fn guess_tokens<'a>(spoken: &'a [u32], cleaned: &[u32], place: &mut usize) -> &'a [u32] {
    let start = if cleaned.is_empty() {
        0
    } else {
        let Some(tail) = cleaned.last_chunk::<MATCHED_TOKENS>() else {
            return &[];
        };
        let Some(distance) = spoken[*place..]
            .array_windows()
            .position(|window| window == tail)
        else {
            return &[];
        };
        *place += distance;
        *place + MATCHED_TOKENS
    };
    &spoken[start..spoken.len().min(start + MAX_GUESSED_TOKENS)]
}

#[cfg(test)]
#[path = "guess_tokens_test.rs"]
mod tests;
