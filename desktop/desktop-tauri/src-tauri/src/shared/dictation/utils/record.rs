use std::sync::mpsc::{Receiver, RecvTimeoutError};
use std::time::Duration;

use anyhow::Result;
use tauri::AppHandle;
use transcribe_cpp::{
    ParakeetBufferedStreamOptions, RunOptions, Session, Stream, StreamExtension, StreamOptions,
};

use crate::shared::audio::types::live_resampler::LiveResampler;
use crate::shared::audio::types::recorder::{Recorder, Recording};
use crate::shared::dictation::types::dictation_command::DictationCommand;
use crate::shared::dictation::types::dictation_status::DictationStatus;
use crate::shared::dictation::utils::set_status::set_status;
use crate::shared::speech_model::constants::speech_model::SPEECH_MODEL_SAMPLE_RATE;

const UPDATE_INTERVAL: Duration = Duration::from_millis(50);
const LEFT_MS: i32 = 5_600;
const CHUNK_MS: i32 = 160;
const RIGHT_MS: i32 = 400;

/// Records until the shortcut is released, and shows a live preview of the words.
pub fn record(
    app: &AppHandle,
    session: &mut Session,
    commands: &Receiver<DictationCommand>,
) -> Result<Recording> {
    let recorder = Recorder::start()?;
    let sample_rate = recorder.sample_rate();
    let mut resampler = LiveResampler::new(sample_rate, SPEECH_MODEL_SAMPLE_RATE)?;
    let options = StreamOptions {
        family: Some(StreamExtension::ParakeetBuffered(
            ParakeetBufferedStreamOptions {
                left_ms: Some(LEFT_MS),
                chunk_ms: Some(CHUNK_MS),
                right_ms: Some(RIGHT_MS),
            },
        )),
        ..Default::default()
    };
    let mut stream = Some(session.stream(&RunOptions::default(), &options)?);
    // Small pieces keep the release of the shortcut responsive on slow computers
    let piece_count = sample_rate as usize * CHUNK_MS as usize / 1_000;
    let mut read_count = 0;
    let mut text = String::new();
    loop {
        let level = recorder.get_level();
        set_status(
            app,
            DictationStatus::Recording {
                level,
                text: text.clone(),
            },
        );
        match commands.recv_timeout(UPDATE_INTERVAL) {
            Ok(DictationCommand::StopRecording) | Err(RecvTimeoutError::Disconnected) => break,
            Ok(_) => continue,
            Err(RecvTimeoutError::Timeout) => {}
        }
        if recorder.get_interruption().is_some() {
            break;
        }
        let Some(live_stream) = &mut stream else {
            continue;
        };
        let samples = recorder.read(read_count, piece_count);
        read_count += samples.len();
        match preview(live_stream, &mut resampler, &samples) {
            Ok(preview_text) => text = preview_text,
            Err(error) => {
                eprintln!("Live preview error: {error:#}");
                stream = None;
            }
        }
    }
    set_status(app, DictationStatus::Transcribing { text });
    Ok(recorder.finish())
}

fn preview(stream: &mut Stream, resampler: &mut LiveResampler, samples: &[f32]) -> Result<String> {
    stream.feed(&resampler.push(samples)?)?;
    Ok(stream.text().display().trim().to_owned())
}
