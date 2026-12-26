use std::collections::BTreeMap;
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use rmcp::handler::server::wrapper::{Json, Parameters};
use rmcp::model::{
    ErrorData, Implementation, ListResourceTemplatesResult, ListResourcesResult,
    PaginatedRequestParams, PromptMessage, ReadResourceRequestParams, ReadResourceResponse,
    ReadResourceResult, Resource, ResourceContents, ResourceTemplate, Role, ServerCapabilities,
    ServerConfig,
};
use rmcp::service::RequestContext;
use rmcp::{
    RoleServer, ServerHandler, prompt, prompt_handler, prompt_router, tool, tool_handler,
    tool_router,
};
use schemars::JsonSchema;
use serde::{Deserialize, Serialize};

const NOTE_URI_PREFIX: &str = "note://";

#[derive(Deserialize, JsonSchema)]
struct AddNoteParams {
    /// Text of the note
    text: String,
}

#[derive(Deserialize, JsonSchema)]
struct DeleteNoteParams {
    /// Id that `add_note` returned
    id: u32,
}

#[derive(Deserialize, JsonSchema)]
struct SummarizeNotesParams {
    /// Who the summary is for
    audience: String,
}

#[derive(Serialize, JsonSchema)]
struct Note {
    id: u32,
    text: String,
}

#[derive(Serialize, JsonSchema)]
struct NoteList {
    notes: Vec<Note>,
}

#[derive(Default)]
struct NoteStore {
    last_id: u32,
    notes: BTreeMap<u32, String>,
}

#[derive(Clone, Default)]
pub struct NoteServer {
    store: Arc<Mutex<NoteStore>>,
}

impl NoteServer {
    fn store(&self) -> MutexGuard<'_, NoteStore> {
        self.store.lock().unwrap_or_else(PoisonError::into_inner)
    }
}

#[tool_router]
impl NoteServer {
    #[tool(description = "Save a note")]
    fn add_note(&self, Parameters(params): Parameters<AddNoteParams>) -> Json<Note> {
        let mut store = self.store();
        store.last_id += 1;
        let id = store.last_id;
        store.notes.insert(id, params.text.clone());
        Json(Note {
            id,
            text: params.text,
        })
    }

    #[tool(description = "List all notes", annotations(read_only_hint = true))]
    fn list_notes(&self) -> Json<NoteList> {
        let notes = self
            .store()
            .notes
            .iter()
            .map(|(&id, text)| Note {
                id,
                text: text.clone(),
            })
            .collect();
        Json(NoteList { notes })
    }

    #[tool(description = "Delete a note")]
    fn delete_note(
        &self,
        Parameters(params): Parameters<DeleteNoteParams>,
    ) -> Result<String, String> {
        self.store()
            .notes
            .remove(&params.id)
            .map(|_| format!("Deleted note {}", params.id))
            .ok_or_else(|| format!("Note {} does not exist", params.id))
    }
}

#[prompt_router]
impl NoteServer {
    #[prompt(description = "Summarize all notes for an audience")]
    fn summarize_notes(
        &self,
        Parameters(params): Parameters<SummarizeNotesParams>,
    ) -> Vec<PromptMessage> {
        let notes = self
            .store()
            .notes
            .values()
            .map(|text| format!("- {text}"))
            .collect::<Vec<_>>()
            .join("\n");
        vec![PromptMessage::new_text(
            Role::User,
            format!("Summarize these notes for {}:\n{notes}", params.audience),
        )]
    }
}

#[tool_handler]
#[prompt_handler]
impl ServerHandler for NoteServer {
    fn get_info(&self) -> ServerConfig {
        ServerConfig::new(
            ServerCapabilities::builder()
                .enable_tools()
                .enable_resources()
                .enable_prompts()
                .build(),
        )
        .with_server_info(Implementation::new(
            env!("CARGO_PKG_NAME"),
            env!("CARGO_PKG_VERSION"),
        ))
        .with_instructions("Keeps short notes in memory until the server stops")
    }

    async fn list_resources(
        &self,
        _request: Option<PaginatedRequestParams>,
        _context: RequestContext<RoleServer>,
    ) -> Result<ListResourcesResult, ErrorData> {
        let resources = self
            .store()
            .notes
            .keys()
            .map(|id| {
                Resource::new(format!("{NOTE_URI_PREFIX}{id}"), format!("Note {id}"))
                    .with_mime_type("text/plain")
            })
            .collect();
        Ok(ListResourcesResult::with_all_items(resources))
    }

    async fn list_resource_templates(
        &self,
        _request: Option<PaginatedRequestParams>,
        _context: RequestContext<RoleServer>,
    ) -> Result<ListResourceTemplatesResult, ErrorData> {
        Ok(ListResourceTemplatesResult::with_all_items(vec![
            ResourceTemplate::new(format!("{NOTE_URI_PREFIX}{{id}}"), "Note")
                .with_mime_type("text/plain"),
        ]))
    }

    async fn read_resource(
        &self,
        request: ReadResourceRequestParams,
        _context: RequestContext<RoleServer>,
    ) -> Result<ReadResourceResponse, ErrorData> {
        let text = request
            .uri
            .strip_prefix(NOTE_URI_PREFIX)
            .and_then(|id| id.parse().ok())
            .and_then(|id: u32| self.store().notes.get(&id).cloned())
            .ok_or_else(|| {
                ErrorData::resource_not_found(format!("{} does not exist", request.uri), None)
            })?;
        let contents = ResourceContents::text(text, request.uri).with_mime_type("text/plain");
        Ok(ReadResourceResult::new(vec![contents]).into())
    }
}
