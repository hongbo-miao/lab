use std::f32::consts::TAU;

use anyhow::Result;

use super::LiveResampler;

#[test]
fn joins_the_pieces_without_gaps() -> Result<()> {
    let samples = (0..48_000)
        .map(|index| (TAU * 440.0 * index as f32 / 48_000.0).sin())
        .collect::<Vec<_>>();
    let mut resampler = LiveResampler::new(48_000, 16_000)?;
    let mut output = Vec::new();
    for piece in samples.chunks(700) {
        output.extend(resampler.push(piece)?);
    }
    assert!((15_000..=16_000).contains(&output.len()));
    let max_step = TAU * 440.0 / 16_000.0 * 1.05;
    let settled = &output[1_000..];
    assert!(
        settled
            .windows(2)
            .all(|pair| (pair[1] - pair[0]).abs() < max_step)
    );
    Ok(())
}
