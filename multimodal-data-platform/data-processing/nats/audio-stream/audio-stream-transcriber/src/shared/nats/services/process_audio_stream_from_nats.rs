use std::collections::HashMap;
use std::collections::hash_map::Entry;
use std::time::Duration;

use anyhow::Result;
use async_nats::jetstream;
use futures_util::StreamExt;
use tracing::{error, info};
use zuoer::SpeechOptions;

use crate::audio_chunk_capnp;
use crate::config::AppConfig;
use crate::shared::audio::utils::decode_flac_bytes_to_pcm_i16::decode_flac_bytes_to_pcm_i16;
use crate::shared::audio::utils::encode_pcm_i16_to_flac_bytes::encode_pcm_i16_to_flac_bytes;
use crate::shared::nats::types::audio_metadata::AudioMetadata;
use crate::shared::nats::utils::publish_transcription::publish_transcription;
use crate::shared::silero_vad::services::silero_vad_processor::{
    SAMPLE_RATE_HZ, SileroVadProcessor,
};
use crate::shared::silero_vad::types::speech_segment::SpeechSegment;
use crate::shared::transcription::services::transcribe_audio::transcribe_audio;

const AUDIO_FORMAT: &str = "flac";

struct DeserializedAudioChunk {
    audio_data: Vec<u8>,
    sample_rate_hz: u32,
    audio_format: String,
}

fn deserialize_audio_chunk(payload: &[u8]) -> Result<DeserializedAudioChunk, capnp::Error> {
    let reader =
        capnp::serialize::read_message_from_flat_slice(&mut &*payload, Default::default())?;
    let audio_chunk = reader.get_root::<audio_chunk_capnp::audio_chunk::Reader>()?;
    Ok(DeserializedAudioChunk {
        audio_data: audio_chunk.get_audio_data()?.to_vec(),
        sample_rate_hz: audio_chunk.get_sample_rate_hz(),
        audio_format: audio_chunk.get_audio_format()?.to_string()?,
    })
}

fn spawn_transcription_task(
    config: &AppConfig,
    reqwest_client: &reqwest::Client,
    jetstream_context: &jetstream::Context,
    stream_id: &str,
    segment: SpeechSegment,
    sample_rate_hz: u32,
    audio_format: &str,
) {
    let flac_data = match encode_pcm_i16_to_flac_bytes(&segment.pcm_samples, sample_rate_hz, 1) {
        Ok(data) => data,
        Err(error) => {
            error!(
                "Failed to encode PCM to FLAC (stream_id={stream_id}, start={:.2}s, end={:.2}s): {error}",
                segment.start_s, segment.end_s
            );
            return;
        }
    };

    let audio_data_for_publish = flac_data.clone();
    let reqwest_client_clone = reqwest_client.clone();
    let config_clone = config.clone();
    let jetstream_context_clone = jetstream_context.clone();
    let stream_id_clone = stream_id.to_string();
    let audio_format_clone = audio_format.to_string();

    info!(
        "Silero VAD segment finalized; sending for transcription (stream_id={stream_id}, start={:.2}s, end={:.2}s, {} samples)",
        segment.start_s,
        segment.end_s,
        segment.pcm_samples.len()
    );

    tokio::spawn(async move {
        match transcribe_audio(
            &reqwest_client_clone,
            &config_clone.transcription_api_base_url,
            &flac_data,
            &config_clone.transcription_model,
            "audio.flac",
            "audio/flac",
        )
        .await
        {
            Ok(transcription_response) => {
                let timestamp_ns = chrono::Utc::now().timestamp_nanos_opt().unwrap_or(0);

                let transcription_subject = format!(
                    "{}.{stream_id_clone}",
                    config_clone.transcription_subject_prefix
                );

                info!(
                    "Transcription completed (stream_id={stream_id_clone}, start={:.2}s, end={:.2}s): {}",
                    segment.start_s, segment.end_s, transcription_response.text
                );

                let audio_metadata = AudioMetadata {
                    sample_rate_hz,
                    audio_data: &audio_data_for_publish,
                    audio_format: &audio_format_clone,
                };

                if let Err(error) = publish_transcription(
                    &jetstream_context_clone,
                    &transcription_subject,
                    &stream_id_clone,
                    timestamp_ns,
                    &transcription_response,
                    &audio_metadata,
                )
                .await
                {
                    error!(
                        "Failed to publish transcription to NATS (stream_id={stream_id_clone}): {error}",
                    );
                }
            }
            Err(error) => {
                error!(
                    "Failed to transcribe Silero VAD audio segment (stream_id={stream_id_clone}, start={:.2}s, end={:.2}s): {error}",
                    segment.start_s, segment.end_s
                );
            }
        }
    });
}

fn process_stream_samples(
    silero_vad_processors: &mut HashMap<String, SileroVadProcessor>,
    stream_id: &str,
    pcm_samples: &[i16],
    speech_options: &SpeechOptions,
) -> Result<Vec<SpeechSegment>> {
    let silero_vad_processor = match silero_vad_processors.entry(stream_id.to_string()) {
        Entry::Occupied(entry) => entry.into_mut(),
        Entry::Vacant(entry) => entry.insert(SileroVadProcessor::new(speech_options.clone())?),
    };
    silero_vad_processor.process_samples(pcm_samples)
}

pub async fn process_audio_stream_from_nats() -> Result<(), Box<dyn std::error::Error>> {
    let config = AppConfig::get();

    info!("Connecting to NATS at {}", config.nats_url);

    let nats_client = async_nats::connect(&config.nats_url).await?;
    let jetstream_context = jetstream::new(nats_client);

    info!(
        "Getting NATS stream: {} for subject filter: {}",
        config.nats_stream_name, config.subject_filter
    );

    let stream = jetstream_context
        .get_stream(&config.nats_stream_name)
        .await?;

    let consumer = stream
        .create_consumer(jetstream::consumer::pull::Config {
            durable_name: Some(config.queue_group.to_string()),
            filter_subject: config.subject_filter.to_string(),
            deliver_policy: jetstream::consumer::DeliverPolicy::New,
            ack_policy: jetstream::consumer::AckPolicy::Explicit,
            ..Default::default()
        })
        .await?;

    info!(
        "Created consumer for stream: {} with subject filter: {}",
        config.nats_stream_name, config.subject_filter
    );

    let mut messages = consumer
        .stream()
        .max_messages_per_batch(100)
        .heartbeat(Duration::from_secs(5))
        .messages()
        .await?;

    let reqwest_client = match reqwest::Client::builder()
        .timeout(Duration::from_secs(20))
        .build()
    {
        Ok(client) => client,
        Err(error) => {
            error!("Failed to create reqwest client: {error}");
            return Err(Box::new(error));
        }
    };

    let speech_options = SileroVadProcessor::build_speech_options(config);
    let mut silero_vad_processors: HashMap<String, SileroVadProcessor> = HashMap::new();

    info!("Starting to process audio messages with Silero VAD from NATS");

    loop {
        match messages.next().await {
            Some(Ok(message)) => {
                let payload = message.payload.to_vec();
                let message_subject = message.subject.to_string();

                // Extract stream_id from subject (e.g., "EMERGENCY_AUDIO_STREAMS.lincoln.fire" -> "lincoln.fire")
                let stream_id = message_subject
                    .split_once('.')
                    .map_or("", |(_, rest)| rest)
                    .to_string();

                let chunk = match deserialize_audio_chunk(&payload) {
                    Ok(result) => result,
                    Err(error) => {
                        error!("Failed to deserialize AudioChunk: {error}");
                        if let Err(error) = message.ack().await {
                            error!("Failed to acknowledge message: {error}");
                        }
                        continue;
                    }
                };

                if chunk.audio_format != AUDIO_FORMAT {
                    error!(
                        "Unsupported audio format: {}. Only {AUDIO_FORMAT} is supported",
                        chunk.audio_format
                    );
                    if let Err(error) = message.ack().await {
                        error!("Failed to acknowledge message: {error}");
                    }
                    continue;
                }

                let (pcm_samples, decoded_sample_rate_hz) =
                    match decode_flac_bytes_to_pcm_i16(&chunk.audio_data) {
                        Ok(result) => result,
                        Err(error) => {
                            error!("Failed to decode FLAC chunk: {error}");
                            if let Err(error) = message.ack().await {
                                error!("Failed to acknowledge message: {error}");
                            }
                            continue;
                        }
                    };

                if decoded_sample_rate_hz != chunk.sample_rate_hz {
                    error!(
                        "Sample rate mismatch: FLAC header reports {decoded_sample_rate_hz} Hz but message metadata reports {} Hz, skipping chunk",
                        chunk.sample_rate_hz
                    );
                    if let Err(error) = message.ack().await {
                        error!("Failed to acknowledge message: {error}");
                    }
                    continue;
                }

                if chunk.sample_rate_hz != SAMPLE_RATE_HZ {
                    error!(
                        "Unsupported sample rate for Silero VAD: {} Hz. Only {SAMPLE_RATE_HZ} Hz is supported",
                        chunk.sample_rate_hz
                    );
                    if let Err(error) = message.ack().await {
                        error!("Failed to acknowledge message: {error}");
                    }
                    continue;
                }

                match process_stream_samples(
                    &mut silero_vad_processors,
                    &stream_id,
                    &pcm_samples,
                    &speech_options,
                ) {
                    Ok(segments) => {
                        for segment in segments {
                            spawn_transcription_task(
                                config,
                                &reqwest_client,
                                &jetstream_context,
                                &stream_id,
                                segment,
                                SAMPLE_RATE_HZ,
                                AUDIO_FORMAT,
                            );
                        }
                    }
                    Err(error) => error!(
                        "Silero VAD failed to process audio (stream_id={stream_id}): {error}"
                    ),
                }

                if let Err(error) = message.ack().await {
                    error!("Failed to acknowledge message: {error}");
                }
            }
            Some(Err(error)) => {
                error!("Error receiving message: {error}");
                break;
            }
            None => {
                info!("Stream ended");
                break;
            }
        }
    }

    for (stream_id, mut silero_vad_processor) in silero_vad_processors {
        if let Some(final_segment) = silero_vad_processor.finalize() {
            info!(
                "Final Silero VAD segment (stream_id={stream_id}, start={:.2}s, end={:.2}s, {} samples)",
                final_segment.start_s,
                final_segment.end_s,
                final_segment.pcm_samples.len()
            );
            spawn_transcription_task(
                config,
                &reqwest_client,
                &jetstream_context,
                &stream_id,
                final_segment,
                SAMPLE_RATE_HZ,
                AUDIO_FORMAT,
            );
        }
    }

    Ok(())
}

#[cfg(test)]
#[path = "process_audio_stream_from_nats_test.rs"]
mod tests;
