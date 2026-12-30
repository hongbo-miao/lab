use transcribe_cpp::VadSegment;

/// The lengths and the middles of the pauses.
pub fn find_pauses(segments: &[VadSegment]) -> Vec<(usize, usize)> {
    segments
        .windows(2)
        .filter_map(|pair| {
            let start = usize::try_from(pair[0].end_sample).ok()?;
            let end = usize::try_from(pair[1].start_sample).ok()?;
            Some((end.checked_sub(start)?, start.midpoint(end)))
        })
        .collect()
}

#[cfg(test)]
#[path = "find_pauses_test.rs"]
mod tests;
