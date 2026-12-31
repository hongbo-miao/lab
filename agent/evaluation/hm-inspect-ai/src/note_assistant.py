import json
from pathlib import Path

from inspect_ai.agent import AgentPrompt, as_solver, react
from inspect_ai.solver import Generate, Solver, TaskState, solver
from inspect_ai.tool import ToolDef, mcp_connection, mcp_server_stdio

NOTES_SERVER_PATH = (
    Path(__file__).parents[3]
    / "model-context-protocol/target/release/model-context-protocol"
)
SHORT_PROMPT = "You are an assistant that looks after the user's notes."
PROMPTS = {
    "short": SHORT_PROMPT,
    "rules": f"""{SHORT_PROMPT}

- Read the notes before you answer anything about the user's life or plans.
- Answer general questions without the notes.
- If the notes don't have the answer, say so.
- Change notes only when the user asks for a change.
- To update a note, delete the old one and save the new one.
- If a request to delete or update fits more than one note, change nothing and ask which one.""",
}


@solver
def note_assistant(prompt: str, notes: list[str]) -> Solver:
    """Fill a fresh notes server, let the assistant work, then record the notes it left."""

    async def solve(state: TaskState, generate: Generate) -> TaskState:
        server = mcp_server_stdio(command=str(NOTES_SERVER_PATH))
        instructions = AgentPrompt(
            instructions=PROMPTS[prompt],
            handoff_prompt=None,
            assistant_prompt=None,
        )
        assistant = as_solver(react(prompt=instructions, tools=[server], submit=False))
        async with mcp_connection(server):
            tools = {ToolDef(tool).name: tool for tool in await server.tools()}
            for note in notes:
                await tools["add_note"](text=note)
            state = await assistant(state, generate)
            result = await tools["list_notes"]()
            content = result if isinstance(result, list) else []
            saved = json.loads("".join(getattr(part, "text", "") for part in content))
            state.store.set("notes", [note["text"] for note in saved["notes"]])
        return state

    return solve
