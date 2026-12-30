use std::sync::{Arc, Mutex, PoisonError};

use anyhow::{Context, Result, bail};
use cpal::traits::{DeviceTrait, HostTrait, StreamTrait};
use cpal::{Device, FromSample, SampleFormat, SizedSample, Stream, StreamConfig};

use crate::shared::audio::utils::get_level::get_level;
use crate::shared::audio::utils::mix_to_mono::mix_to_mono;

const MAX_RECORDING_SECONDS: usize = 300;
const LEVELS_PER_SECOND: usize = 20;

pub struct Recording {
    pub samples: Vec<f32>,
    pub sample_rate: u32,
}

pub struct Recorder {
    stream: Stream,
    samples: Arc<Mutex<Vec<f32>>>,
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
        let stream = match sample_format {
            SampleFormat::F32 => build_stream::<f32>(&device, config, samples.clone()),
            SampleFormat::I16 => build_stream::<i16>(&device, config, samples.clone()),
            SampleFormat::I32 => build_stream::<i32>(&device, config, samples.clone()),
            _ => bail!("The microphone format {sample_format} is not supported"),
        }?;
        stream.play()?;
        Ok(Self {
            stream,
            samples,
            sample_rate,
        })
    }

    pub fn get_level(&self) -> f32 {
        let samples = self.samples.lock().unwrap_or_else(PoisonError::into_inner);
        let count = self.sample_rate as usize / LEVELS_PER_SECOND;
        get_level(&samples[samples.len().saturating_sub(count)..])
    }

    pub fn finish(self) -> Recording {
        drop(self.stream);
        let samples =
            std::mem::take(&mut *self.samples.lock().unwrap_or_else(PoisonError::into_inner));
        Recording {
            samples,
            sample_rate: self.sample_rate,
        }
    }
}

fn build_stream<T>(
    device: &Device,
    config: StreamConfig,
    recorded_samples: Arc<Mutex<Vec<f32>>>,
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
        |error| eprintln!("Microphone error: {error}"),
        None,
    )?)
}
