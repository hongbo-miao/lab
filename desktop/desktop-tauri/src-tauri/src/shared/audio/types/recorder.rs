use std::sync::{Arc, Mutex, PoisonError};

use anyhow::{Context, Result, bail};
use cpal::traits::{DeviceTrait, HostTrait, StreamTrait};
use cpal::{Device, ErrorKind, FromSample, SampleFormat, SizedSample, Stream, StreamConfig};

use crate::shared::audio::utils::get_level::get_level;
use crate::shared::audio::utils::mix_to_mono::mix_to_mono;

const MAX_RECORDING_SECONDS: usize = 300;
const LEVELS_PER_SECOND: usize = 20;

pub struct Recording {
    pub samples: Vec<f32>,
    pub sample_rate: u32,
    pub interruption: Option<String>,
}

pub struct Recorder {
    stream: Stream,
    samples: Arc<Mutex<Vec<f32>>>,
    stream_error: Arc<Mutex<Option<String>>>,
    sample_rate: u32,
}

impl Recorder {
    pub fn start() -> Result<Self> {
        let device = cpal::default_host()
            .default_input_device()
            .context("No microphone was found")?;
        let supported_config = device.default_input_config()?;
        let sample_format = supported_config.sample_format();
        let config = StreamConfig::from(supported_config);
        let sample_rate = config.sample_rate;
        let samples = Arc::new(Mutex::new(Vec::new()));
        let stream_error = Arc::new(Mutex::new(None));
        let on_error = {
            let stream_error = stream_error.clone();
            move |error: cpal::Error| {
                if matches!(
                    error.kind(),
                    ErrorKind::DeviceNotAvailable
                        | ErrorKind::HostUnavailable
                        | ErrorKind::StreamInvalidated
                ) {
                    *stream_error.lock().unwrap_or_else(PoisonError::into_inner) =
                        Some(format!("The microphone stopped: {error}"));
                } else {
                    eprintln!("Microphone error: {error}");
                }
            }
        };
        let stream = match sample_format {
            SampleFormat::F32 => build_stream::<f32>(&device, config, samples.clone(), on_error),
            SampleFormat::F64 => build_stream::<f64>(&device, config, samples.clone(), on_error),
            SampleFormat::I16 => build_stream::<i16>(&device, config, samples.clone(), on_error),
            SampleFormat::I24 => {
                build_stream::<cpal::I24>(&device, config, samples.clone(), on_error)
            }
            SampleFormat::I32 => build_stream::<i32>(&device, config, samples.clone(), on_error),
            SampleFormat::U16 => build_stream::<u16>(&device, config, samples.clone(), on_error),
            _ => bail!("The microphone format {sample_format} is not supported"),
        }?;
        stream.play()?;
        Ok(Self {
            stream,
            samples,
            stream_error,
            sample_rate,
        })
    }

    /// Why the recording can't go on, if the microphone stopped or the time limit is reached.
    pub fn get_interruption(&self) -> Option<String> {
        let stream_error = self
            .stream_error
            .lock()
            .unwrap_or_else(PoisonError::into_inner)
            .clone();
        let sample_count = self
            .samples
            .lock()
            .unwrap_or_else(PoisonError::into_inner)
            .len();
        let is_full = sample_count >= self.sample_rate as usize * MAX_RECORDING_SECONDS;
        stream_error.or_else(|| {
            is_full.then(|| {
                format!(
                    "Recording stopped after {} minutes",
                    MAX_RECORDING_SECONDS / 60
                )
            })
        })
    }

    pub fn get_level(&self) -> f32 {
        let samples = self.samples.lock().unwrap_or_else(PoisonError::into_inner);
        let count = self.sample_rate as usize / LEVELS_PER_SECOND;
        get_level(&samples[samples.len().saturating_sub(count)..])
    }

    pub fn sample_rate(&self) -> u32 {
        self.sample_rate
    }

    pub fn read(&self, start: usize, max_count: usize) -> Vec<f32> {
        let samples = self.samples.lock().unwrap_or_else(PoisonError::into_inner);
        let end = samples.len().min(start + max_count);
        samples[start..end].to_vec()
    }

    pub fn finish(self) -> Recording {
        let interruption = self.get_interruption();
        drop(self.stream);
        let samples =
            std::mem::take(&mut *self.samples.lock().unwrap_or_else(PoisonError::into_inner));
        Recording {
            samples,
            sample_rate: self.sample_rate,
            interruption,
        }
    }
}

fn build_stream<T>(
    device: &Device,
    config: StreamConfig,
    recorded_samples: Arc<Mutex<Vec<f32>>>,
    on_error: impl FnMut(cpal::Error) + Send + 'static,
) -> Result<Stream>
where
    T: SizedSample,
    f32: FromSample<T>,
{
    let channel_count = usize::from(config.channels);
    let max_sample_count = config.sample_rate as usize * MAX_RECORDING_SECONDS;
    Ok(device.build_input_stream(
        config,
        move |samples: &[T], _: &_| {
            let mut recorded_samples = recorded_samples
                .lock()
                .unwrap_or_else(PoisonError::into_inner);
            let free_count = max_sample_count.saturating_sub(recorded_samples.len());
            recorded_samples.extend(mix_to_mono(samples, channel_count).take(free_count));
        },
        on_error,
        None,
    )?)
}
