use std::time::Duration;

use ffmpeg_sidecar::command::FfmpegCommand;
use tokio::io::AsyncReadExt;
use tokio::process::ChildStdout;
use tokio::sync::broadcast;
use tracing::{error, info};

use crate::config::AppConfig;
use crate::shared::audio::utils::convert_pcm_bytes_to_wav::convert_pcm_bytes_to_wav;
use crate::shared::police_audio_stream::utils::spawn_transcription_and_broadcast::spawn_transcription_and_broadcast;
use crate::shared::silero_vad::services::silero_vad_processor::SileroVadProcessor;
use crate::shared::silero_vad::types::speech_segment::SpeechSegment;

fn transcribe_segment(
    reqwest_client: &reqwest::Client,
    config: &AppConfig,
    server_sent_event_sender: &broadcast::Sender<String>,
    police_stream_id: &str,
    segment: SpeechSegment,
) {
    let pcm_bytes: Vec<u8> = segment
        .pcm_samples
        .iter()
        .flat_map(|sample| sample.to_le_bytes())
        .collect();
    let wav_data = match convert_pcm_bytes_to_wav(&pcm_bytes) {
        Ok(data) => data,
        Err(error) => {
            error!("Failed to convert PCM to WAV (police_stream_id={police_stream_id}): {error}");
            return;
        }
    };

    info!(
        "Silero VAD segment finalized; sending for transcription (police_stream_id={police_stream_id}, start={:.2}s, end={:.2}s, wav_size={})",
        segment.start_s,
        segment.end_s,
        wav_data.len()
    );

    spawn_transcription_and_broadcast(
        reqwest_client.clone(),
        config,
        server_sent_event_sender.clone(),
        police_stream_id.to_string(),
        wav_data,
    );
}

pub async fn process_police_audio_stream(
    police_stream_id: String,
    stream_url: String,
    audio_sender: broadcast::Sender<Vec<u8>>,
    server_sent_event_sender: broadcast::Sender<String>,
) {
    let config = AppConfig::get();

    info!(
        "Starting police audio stream processing for {}",
        police_stream_id
    );

    loop {
        let mut silero_vad_processor =
            match SileroVadProcessor::new(SileroVadProcessor::build_speech_options(config)) {
                Ok(processor) => processor,
                Err(error) => {
                    error!("Failed to initialize Silero VAD for {police_stream_id}: {error}");
                    tokio::time::sleep(tokio::time::Duration::from_secs(5)).await;
                    continue;
                }
            };

        let mut ffmpeg_child = match FfmpegCommand::new()
            .input(&stream_url)
            .arg("-nostdin")
            .hide_banner()
            .args(["-loglevel", "quiet"])
            .filter_complex(
                "pan=mono|c0=0.707107*FL+0.707107*FR,aresample=resampler=soxr:sample_rate=16000",
            )
            .format("s16le")
            .pipe_stdout()
            .spawn()
        {
            Ok(child) => child,
            Err(error) => {
                error!("Failed to spawn ffmpeg for {police_stream_id}: {error}");
                tokio::time::sleep(tokio::time::Duration::from_secs(5)).await;
                continue;
            }
        };

        let stdout = ffmpeg_child
            .as_inner_mut()
            .stdout
            .take()
            .expect("ffmpeg child process did not have a stdout pipe");

        let mut stdout =
            ChildStdout::from_std(stdout).expect("Failed to convert to tokio ChildStdout");

        // Reuse a single reqwest client for all transcription calls
        let reqwest_client = match reqwest::Client::builder()
            .timeout(Duration::from_secs(20))
            .build()
        {
            Ok(client) => client,
            Err(_) => {
                error!("Failed to create reqwest client for {}", police_stream_id);
                continue;
            }
        };

        loop {
            let mut buffer = vec![0u8; 6400];
            let mut filled = 0usize;
            while filled < buffer.len() {
                match stdout.read(&mut buffer[filled..]).await {
                    Ok(0) => {
                        filled = 0;
                        break;
                    }
                    Ok(bytes_read) => {
                        filled += bytes_read;
                    }
                    Err(_) => {
                        filled = 0;
                        break;
                    }
                }
            }
            if filled == 0 {
                break;
            }

            // Broadcast raw audio chunk as-is for clients
            let _ = audio_sender.send(buffer.clone());

            let pcm_samples: Vec<i16> = buffer[..filled]
                .as_chunks::<2>()
                .0
                .iter()
                .map(|bytes| i16::from_le_bytes(*bytes))
                .collect();
            match silero_vad_processor.process_samples(&pcm_samples) {
                Ok(segments) => {
                    for segment in segments {
                        transcribe_segment(
                            &reqwest_client,
                            config,
                            &server_sent_event_sender,
                            &police_stream_id,
                            segment,
                        );
                    }
                }
                Err(error) => {
                    error!("Silero VAD failed to process audio for {police_stream_id}: {error}");
                }
            }
        }

        // Handle any final segment when stream ends
        if let Some(segment) = silero_vad_processor.finalize() {
            transcribe_segment(
                &reqwest_client,
                config,
                &server_sent_event_sender,
                &police_stream_id,
                segment,
            );
        }

        // Clean up the process
        if let Err(error) = ffmpeg_child.kill() {
            error!("Failed to kill ffmpeg process for {police_stream_id}: {error}");
        }

        // Wait before retrying
        tokio::time::sleep(tokio::time::Duration::from_secs(5)).await;
    }
}
