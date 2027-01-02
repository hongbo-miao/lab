use std::time::Duration;

use anyhow::{Context, Result};
use async_nats::jetstream;
use async_nats::jetstream::AckKind;
use futures_util::StreamExt;
use sqlx::PgPool;
use tracing::{error, info, warn};

use crate::config::AppConfig;
use crate::shared::nats::utils::deserialize_transcript::deserialize_transcript;
use crate::shared::postgres::services::write_transcription_to_postgres::write_transcription_to_postgres;

const WRITE_RETRY_DELAY: Duration = Duration::from_secs(10);

pub async fn subscribe_transcriptions_from_nats(pool: PgPool) -> Result<()> {
    let config = AppConfig::get();

    info!(
        "Connecting to NATS server at {} for stream {}",
        config.nats_url, config.nats_stream_name
    );

    let client = async_nats::connect(&config.nats_url)
        .await
        .context("Failed to connect to NATS server")?;

    let jetstream_context = jetstream::new(client);

    let stream = jetstream_context
        .get_stream(&config.nats_stream_name)
        .await
        .context(format!("Failed to get stream: {}", config.nats_stream_name))?;

    info!(
        "Creating consumer for stream: {} with subject filter: {}",
        config.nats_stream_name, config.subject_filter
    );

    let consumer = stream
        .create_consumer(jetstream::consumer::pull::Config {
            durable_name: Some(config.queue_group.clone()),
            filter_subject: config.subject_filter.clone(),
            ..Default::default()
        })
        .await
        .context("Failed to create consumer")?;

    let mut messages = consumer
        .messages()
        .await
        .context("Failed to get message stream")?;

    info!("Successfully subscribed to NATS stream. Waiting for messages...");

    while let Some(message_result) = messages.next().await {
        match message_result {
            Ok(message) => {
                let ack_kind = match deserialize_transcript(message.payload.as_ref()) {
                    Ok(transcript) => {
                        match write_transcription_to_postgres(&pool, &transcript).await {
                            Ok(()) => AckKind::Ack,
                            Err(_) => AckKind::Nak(Some(WRITE_RETRY_DELAY)),
                        }
                    }
                    Err(error) => {
                        error!("Failed to deserialize message, dropping it: {error:#}");
                        AckKind::Term
                    }
                };

                if let Err(error) = message.ack_with(ack_kind).await {
                    error!("Failed to acknowledge message: {error}");
                }
            }
            Err(error) => {
                warn!("Error receiving message from NATS: {error}");
            }
        }
    }

    info!("NATS subscription ended");
    Ok(())
}
