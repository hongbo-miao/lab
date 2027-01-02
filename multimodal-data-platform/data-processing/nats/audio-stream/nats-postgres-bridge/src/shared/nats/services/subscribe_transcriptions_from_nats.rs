use std::time::Duration;

use anyhow::{Context, Result};
use async_nats::jetstream;
use async_nats::jetstream::AckKind;
use async_nats::jetstream::consumer::pull;
use futures_util::StreamExt;
use sqlx::PgPool;
use tracing::{error, info, warn};

use crate::config::AppConfig;
use crate::shared::nats::utils::deserialize_transcript::deserialize_transcript;
use crate::shared::postgres::services::write_transcription_to_postgres::write_transcription_to_postgres;

const WRITE_RETRY_DELAY: Duration = Duration::from_secs(10);

fn build_consumer_config(queue_group: &str, subject_filter: &str) -> pull::Config {
    pull::Config {
        durable_name: Some(queue_group.to_string()),
        filter_subject: subject_filter.to_string(),
        ..Default::default()
    }
}

async fn process_message(pool: &PgPool, payload: &[u8]) -> AckKind {
    match deserialize_transcript(payload) {
        Ok(transcript) => match write_transcription_to_postgres(pool, &transcript).await {
            Ok(()) => AckKind::Ack,
            Err(_) => AckKind::Nak(Some(WRITE_RETRY_DELAY)),
        },
        Err(error) => {
            error!("Failed to deserialize message, dropping it: {error:#}");
            AckKind::Term
        }
    }
}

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
        .create_consumer(build_consumer_config(
            &config.queue_group,
            &config.subject_filter,
        ))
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
                let ack_kind = process_message(&pool, message.payload.as_ref()).await;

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

#[cfg(test)]
mod tests {
    use sqlx::postgres::PgPoolOptions;

    use super::*;
    use crate::transcription_capnp;

    fn build_unreachable_pool() -> PgPool {
        PgPoolOptions::new()
            .acquire_timeout(Duration::from_millis(100))
            .connect_lazy("postgres://postgres@127.0.0.1:1/postgres")
            .unwrap()
    }

    #[tokio::test]
    async fn failed_write_is_retried() {
        let mut message = capnp::message::Builder::new_default();
        message
            .init_root::<transcription_capnp::transcription::Builder>()
            .set_stream_id("lincoln.fire");
        let payload = capnp::serialize::write_message_to_words(&message);

        let ack_kind = process_message(&build_unreachable_pool(), &payload).await;

        assert!(matches!(ack_kind, AckKind::Nak(Some(_))));
    }

    #[tokio::test]
    async fn undecodable_message_is_dropped() {
        let ack_kind = process_message(&build_unreachable_pool(), b"invalid").await;

        assert!(matches!(ack_kind, AckKind::Term));
    }

    #[test]
    fn consumer_resumes_after_restart() {
        let consumer_config = build_consumer_config("queue_group", "subject.*");

        assert_eq!(consumer_config.durable_name.as_deref(), Some("queue_group"));
    }
}
