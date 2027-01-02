use std::sync::LazyLock;

use tokio::sync::broadcast;

use crate::shared::server_sent_event::types::server_sent_event_message::ServerSentEventMessage;

pub static SERVER_SENT_EVENT_SENDER: LazyLock<broadcast::Sender<String>> = LazyLock::new(|| {
    let (sender, _) = broadcast::channel(1000);
    sender
});

pub struct ServerSentEventManager;

impl ServerSentEventManager {
    pub fn new() -> Self {
        Self
    }

    pub fn subscribe(&self) -> broadcast::Receiver<String> {
        SERVER_SENT_EVENT_SENDER.subscribe()
    }

    pub async fn publish_json(
        &self,
        payload: &ServerSentEventMessage,
    ) -> Result<(), Box<dyn std::error::Error>> {
        let json_data = serde_json::to_string(payload)?;

        match SERVER_SENT_EVENT_SENDER.send(json_data) {
            Ok(_) => Ok(()),
            Err(broadcast::error::SendError(_)) => {
                // No active subscribers, which is fine
                Ok(())
            }
        }
    }
}

pub static SERVER_SENT_EVENT_MANAGER: LazyLock<ServerSentEventManager> =
    LazyLock::new(ServerSentEventManager::new);

#[cfg(test)]
#[path = "server_sent_event_manager_test.rs"]
mod tests;
