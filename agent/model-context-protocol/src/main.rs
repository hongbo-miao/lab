mod note_server;
#[cfg(test)]
mod note_server_test;

use anyhow::Result;
use note_server::NoteServer;
use rmcp::ServiceExt;
use rmcp::transport::stdio;

#[tokio::main]
async fn main() -> Result<()> {
    let service = NoteServer::default().serve(stdio()).await?;
    service.waiting().await?;
    Ok(())
}
