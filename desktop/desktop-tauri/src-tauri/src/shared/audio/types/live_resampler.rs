use anyhow::Result;
use rubato::audioadapter_buffers::direct::InterleavedSlice;
use rubato::{Fft, FixedSync, Resampler};

const CHUNK_SIZE: usize = 1024;

/// Resamples audio that arrives in pieces, without gaps between the pieces.
pub struct LiveResampler {
    resampler: Fft<f32>,
    waiting_samples: Vec<f32>,
}

impl LiveResampler {
    pub fn new(from_rate: u32, to_rate: u32) -> Result<Self> {
        Ok(Self {
            resampler: Fft::new(
                from_rate as usize,
                to_rate as usize,
                CHUNK_SIZE,
                1,
                FixedSync::Input,
            )?,
            waiting_samples: Vec::new(),
        })
    }

    pub fn push(&mut self, samples: &[f32]) -> Result<Vec<f32>> {
        self.waiting_samples.extend(samples);
        let mut output = Vec::new();
        loop {
            let count = self.resampler.input_frames_next();
            if self.waiting_samples.len() < count {
                return Ok(output);
            }
            let chunk = self.waiting_samples.drain(..count).collect::<Vec<_>>();
            let input = InterleavedSlice::new(&chunk, 1, count)?;
            output.extend(self.resampler.process(&input, None)?.take_data());
        }
    }
}

#[cfg(test)]
#[path = "live_resampler_test.rs"]
mod tests;
