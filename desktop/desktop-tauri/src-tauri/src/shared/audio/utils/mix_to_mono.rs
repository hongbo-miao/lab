use cpal::{FromSample, Sample};

pub fn mix_to_mono<T>(samples: &[T], channel_count: usize) -> impl Iterator<Item = f32>
where
    T: Sample,
    f32: FromSample<T>,
{
    samples.chunks_exact(channel_count).map(move |frame| {
        frame
            .iter()
            .map(|sample| f32::from_sample(*sample))
            .sum::<f32>()
            / channel_count as f32
    })
}

#[cfg(test)]
#[path = "mix_to_mono_test.rs"]
mod tests;
