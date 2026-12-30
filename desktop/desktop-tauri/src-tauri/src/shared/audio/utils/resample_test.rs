use std::f32::consts::TAU;

use anyhow::Result;

use super::resample;
use crate::shared::audio::utils::get_level::get_level;

fn create_tone(frequency: f32, sample_rate: u32) -> Vec<f32> {
    (0..sample_rate)
        .map(|index| (TAU * frequency * index as f32 / sample_rate as f32).sin())
        .collect()
}

#[test]
fn keeps_the_duration_and_the_voice() -> Result<()> {
    let samples = resample(&create_tone(440.0, 48_000), 48_000, 16_000)?;
    assert_eq!(samples.len(), 16_000);
    assert!((get_level(&samples) - 0.707).abs() < 0.01);
    Ok(())
}

#[test]
fn removes_sounds_that_the_new_rate_cannot_hold() -> Result<()> {
    let samples = resample(&create_tone(12_000.0, 48_000), 48_000, 16_000)?;
    assert!(get_level(&samples) < 0.01);
    Ok(())
}
