use transcribe_cpp::VadSegment;

/// The middle of the longest pause that has at least `margin` samples on both sides.
pub fn find_pause(segments: &[VadSegment], sample_count: usize, margin: usize) -> Option<usize> {
    segments
        .windows(2)
        .filter_map(|pair| {
            let start = usize::try_from(pair[0].end_sample).ok()?;
            let end = usize::try_from(pair[1].start_sample).ok()?;
            Some((end.checked_sub(start)?, start.midpoint(end)))
        })
        .filter(|(_, middle)| (margin..=sample_count.saturating_sub(margin)).contains(middle))
        .max_by_key(|(length, _)| *length)
        .map(|(_, middle)| middle)
}

#[cfg(test)]
#[path = "find_pause_test.rs"]
mod tests;
