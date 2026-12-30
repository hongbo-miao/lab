/// Root mean square loudness, from 0 for silence to 1.
pub fn get_level(samples: &[f32]) -> f32 {
    if samples.is_empty() {
        return 0.0;
    }
    let power = samples.iter().map(|sample| sample * sample).sum::<f32>() / samples.len() as f32;
    power.sqrt().min(1.0)
}

#[cfg(test)]
#[path = "get_level_test.rs"]
mod tests;
