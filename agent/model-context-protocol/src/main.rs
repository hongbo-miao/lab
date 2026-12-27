mod note_server;
#[cfg(test)]
mod note_server_test;

use std::sync::Arc;
use std::time::Duration;

use anyhow::Result;
use note_server::NoteServer;
use rmcp::ServiceExt;
use rmcp::transport::stdio;

/// Reads a PostHog variable, warning on stderr because stdout carries the protocol
fn posthog_env(name: &str) -> String {
    let value = std::env::var(name).unwrap_or_default();
    if value.trim().is_empty() {
        eprintln!(
            "{name} variable required by PostHog is missing or un-configured, this causes events to be silently missed. This error stops appearing once {name} is configured"
        );
    }
    value
}

/// A blank token gives a disabled client, so the server still starts without PostHog
async fn posthog_client() -> posthog::Client {
    let token = posthog_env("POSTHOG_PROJECT_TOKEN");
    let host = posthog_env("POSTHOG_HOST");
    if host.trim().is_empty() {
        posthog::client(token.as_str()).await
    } else {
        posthog::client((token.as_str(), host.as_str())).await
    }
}

#[tokio::main]
async fn main() -> Result<()> {
    let posthog = Arc::new(posthog_client().await);
    let server = posthog::mcp::instrument(NoteServer::default(), posthog.clone());
    let result = async {
        server.serve(stdio()).await?.waiting().await?;
        anyhow::Ok(())
    }
    .await;
    // Send queued events before exiting, without letting a slow host hold the process open
    let _ = tokio::time::timeout(Duration::from_secs(3), posthog.shutdown()).await;
    result
}
