# Model Context Protocol

A small Model Context Protocol (MCP) server in Rust that lets an AI assistant keep notes. It shows the three things a server can offer:

| Kind     | Name                                    | What it does                           |
| -------- | --------------------------------------- | -------------------------------------- |
| Tool     | `add_note`, `list_notes`, `delete_note` | Actions the model can take             |
| Resource | `note://{id}`                           | Data the app can read                  |
| Prompt   | `summarize_notes`                       | A ready-made request the user can pick |

```mermaid
flowchart LR
    User([You]) --> App["MCP client<br/>Claude Code or MCP Inspector"]

    subgraph Server ["Rust server"]
        Tools["Tools<br/>add_note, list_notes, delete_note"]
        Resource["Resource<br/>note://{id}"]
        Prompt["Prompt<br/>summarize_notes"]
        Notes[(Notes in memory)]
    end

    App -->|"the model acts"| Tools
    App -->|"the app reads"| Resource
    App -->|"you pick"| Prompt
    Tools -->|"change and list"| Notes
    Resource -->|"read"| Notes
    Prompt -->|"read"| Notes
```

The client starts the server and talks to it over standard input and output. Notes stay in memory until the server stops.

## Try it in the browser

```bash
just dev
```

This opens the MCP Inspector, where you can call each tool by hand.

## Use it from Claude Code

```bash
cargo build --release
claude mcp add notes -- "$(pwd)/target/release/model-context-protocol"
```

Then ask Claude: "Save a note to buy milk, then list my notes."
