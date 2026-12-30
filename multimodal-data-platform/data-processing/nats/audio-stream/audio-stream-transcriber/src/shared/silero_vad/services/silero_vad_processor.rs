use std::time::Duration;

use anyhow::{Result, anyhow};
use rustvani_vad::{SAMPLES_PER_WINDOW, SileroVad};
use zuoer::{SpeechOptions, SpeechSegmenter};

use crate::config::AppConfig;
use crate::shared::silero_vad::types::speech_segment::SpeechSegment;

pub const SAMPLE_RATE_HZ: u32 = 16_000;

pub struct SileroVadProcessor {
    silero_vad: SileroVad,
    segmenter: SpeechSegmenter,
    pcm_buffer: Vec<i16>,
    pcm_buffer_start_sample: u64,
    processed_sample_count: usize,
}

impl SileroVadProcessor {
    pub fn build_speech_options(app_config: &AppConfig) -> SpeechOptions {
        SpeechOptions::new()
            .with_start_threshold(app_config.silero_vad_speech_threshold)
            .with_min_speech_duration(Duration::from_millis(
                app_config.silero_vad_min_speech_duration_ms,
            ))
            .with_min_silence_duration(Duration::from_millis(
                app_config.silero_vad_min_silence_duration_ms,
            ))
            .with_speech_pad(Duration::from_millis(
                app_config.silero_vad_padding_duration_ms,
            ))
    }

    pub fn new(speech_options: SpeechOptions) -> Result<Self> {
        Ok(Self {
            silero_vad: SileroVad::new().map_err(|error| anyhow!(error))?,
            segmenter: SpeechSegmenter::new(speech_options),
            pcm_buffer: Vec::new(),
            pcm_buffer_start_sample: 0,
            processed_sample_count: 0,
        })
    }

    pub fn process_samples(&mut self, pcm_samples: &[i16]) -> Result<Vec<SpeechSegment>> {
        self.pcm_buffer.extend_from_slice(pcm_samples);
        let mut segments = Vec::new();
        while self.pcm_buffer.len() - self.processed_sample_count >= SAMPLES_PER_WINDOW {
            let window_end = self.processed_sample_count + SAMPLES_PER_WINDOW;
            let window_bytes: Vec<u8> = self.pcm_buffer[self.processed_sample_count..window_end]
                .iter()
                .flat_map(|sample| sample.to_le_bytes())
                .collect();
            let speech_probability = self
                .silero_vad
                .infer(&window_bytes)
                .map_err(|error| anyhow!(error))?;
            self.processed_sample_count = window_end;

            if let Some(run) = self.segmenter.push_probability(speech_probability) {
                segments.push(self.extract_segment(&run));
            }
            if !self.segmenter.is_active() {
                self.trim_pcm_buffer();
            }
        }
        Ok(segments)
    }

    pub fn finalize(&mut self) -> Option<SpeechSegment> {
        let run = self.segmenter.finish()?;
        Some(self.extract_segment(&run))
    }

    fn extract_segment(&self, run: &zuoer::SpeechSegment) -> SpeechSegment {
        let start_idx = (run.start_sample() - self.pcm_buffer_start_sample) as usize;
        let end_idx = (run.end_sample() - self.pcm_buffer_start_sample) as usize;
        SpeechSegment {
            start_s: run.start_seconds(),
            end_s: run.end_seconds(),
            pcm_samples: self.pcm_buffer[start_idx..end_idx].to_vec(),
        }
    }

    // Between segments, keep only the padding that the next one can still need
    fn trim_pcm_buffer(&mut self) {
        let removed_sample_count = self
            .processed_sample_count
            .saturating_sub(self.segmenter.options().speech_pad_samples() as usize);
        self.pcm_buffer.drain(..removed_sample_count);
        self.pcm_buffer_start_sample += removed_sample_count as u64;
        self.processed_sample_count -= removed_sample_count;
    }
}

#[cfg(test)]
#[path = "silero_vad_processor_test.rs"]
mod tests;
