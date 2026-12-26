use anyhow::Result;
use rmcp::model::{
    CallToolRequestParams, CallToolResult, GetPromptRequestParams, ProtocolVersion,
    ReadResourceRequestParams,
};
use rmcp::service::RunningService;
use rmcp::{ClientLifecycleMode, ClientServiceExt, RoleClient, ServiceExt};
use serde_json::{Value, json};

use crate::note_server::NoteServer;

type Client = RunningService<RoleClient, ()>;

async fn connect() -> Result<Client> {
    let (server_transport, client_transport) = tokio::io::duplex(4096);
    tokio::spawn(async move {
        let service = NoteServer::default().serve(server_transport).await?;
        service.waiting().await?;
        anyhow::Ok(())
    });
    let lifecycle = ClientLifecycleMode::Discover {
        preferred_versions: vec![ProtocolVersion::V_2026_07_28],
    };
    Ok(().serve_with_lifecycle(client_transport, lifecycle).await?)
}

async fn call_tool(
    client: &Client,
    name: &'static str,
    arguments: Value,
) -> Result<CallToolResult> {
    let arguments = arguments.as_object().cloned().unwrap_or_default();
    let params = CallToolRequestParams::new(name).with_arguments(arguments);
    Ok(client.call_tool(params).await?)
}

#[tokio::test]
async fn test_adds_lists_and_deletes_notes() -> Result<()> {
    let client = connect().await?;

    let added = call_tool(&client, "add_note", json!({ "text": "Buy milk" })).await?;
    let note = json!({ "id": 1, "text": "Buy milk" });
    assert_eq!(added.structured_content, Some(note.clone()));

    let listed = call_tool(&client, "list_notes", json!({})).await?;
    assert_eq!(listed.structured_content, Some(json!({ "notes": [note] })));

    let deleted = call_tool(&client, "delete_note", json!({ "id": 1 })).await?;
    assert_ne!(deleted.is_error, Some(true));

    let deleted_again = call_tool(&client, "delete_note", json!({ "id": 1 })).await?;
    assert_eq!(deleted_again.is_error, Some(true));
    Ok(())
}

#[tokio::test]
async fn test_reads_note_as_resource() -> Result<()> {
    let client = connect().await?;
    call_tool(&client, "add_note", json!({ "text": "Buy milk" })).await?;

    let resources = client.list_all_resources().await?;
    assert_eq!(resources.len(), 1);
    assert_eq!(resources[0].uri, "note://1");

    let result = client
        .read_resource(ReadResourceRequestParams::new("note://1"))
        .await?;
    let contents = serde_json::to_value(&result.contents)?;
    assert_eq!(contents[0]["text"], "Buy milk");

    let missing = client
        .read_resource(ReadResourceRequestParams::new("note://2"))
        .await;
    assert!(missing.is_err());
    Ok(())
}

#[tokio::test]
async fn test_fills_prompt_with_notes() -> Result<()> {
    let client = connect().await?;
    call_tool(&client, "add_note", json!({ "text": "Buy milk" })).await?;

    let arguments = json!({ "audience": "a child" });
    let params = GetPromptRequestParams::new("summarize_notes")
        .with_arguments(arguments.as_object().cloned().unwrap_or_default());
    let prompt = client.get_prompt(params).await?;

    let messages = serde_json::to_value(&prompt.messages)?;
    assert_eq!(
        messages[0]["content"]["text"],
        "Summarize these notes for a child:\n- Buy milk"
    );
    Ok(())
}
