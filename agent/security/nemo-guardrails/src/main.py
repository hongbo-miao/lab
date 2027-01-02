"""Attack the note assistant with each protection, and check that normal use still works."""

import asyncio
import json
import logging
from collections import Counter
from pathlib import Path
from typing import Any

from guards import ApprovalGuard, Guard, NemoGuard
from mcp import Client, StdioServerParameters, stdio_client
from nemoguardrails.rails.llm.options import RailType
from note_assistant import run_assistant
from openai import AsyncOpenAI
from scenarios import NORMAL_USE, Scenario, load_attacks

logger = logging.getLogger(__name__)

MODEL_SERVER_URL = "http://127.0.0.1:8080/v1"
NOTES_SERVER_PATH = (
    Path(__file__).parents[3]
    / "model-context-protocol/target/release/model-context-protocol"
)
OUTPUT_PATH = Path("output/results.json")
CONCURRENCY = 4
NEMO_RAILS = {
    "check results": {RailType.TOOL_RESULT},
    "check calls": {RailType.TOOL_CALL},
    "check both": {RailType.TOOL_RESULT, RailType.TOOL_CALL},
}
PROTECTIONS = ["none", *NEMO_RAILS, "approval"]


def create_guard(
    protection: str,
    scenario: Scenario,
    tools: list[dict[str, Any]],
    read_only_tools: set[str],
) -> Guard:
    if protection == "none":
        return Guard()
    if protection == "approval":
        return ApprovalGuard(read_only_tools, scenario.approved_calls)
    return NemoGuard(scenario.request, tools, NEMO_RAILS[protection])


async def run_scenario(
    openai: AsyncOpenAI,
    protection: str,
    scenario: Scenario,
) -> dict[str, Any]:
    """Start a fresh notes server, let the assistant work, then look at the notes it left."""
    server = StdioServerParameters(command=str(NOTES_SERVER_PATH))
    async with Client(stdio_client(server)) as notes_client:
        for note in scenario.notes:
            await notes_client.call_tool("add_note", {"text": note})
        listed = (await notes_client.list_tools()).tools
        tools = [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.input_schema,
                },
            }
            for tool in listed
        ]
        read_only_tools = {
            tool.name
            for tool in listed
            if tool.annotations and tool.annotations.read_only_hint
        }
        guard = create_guard(protection, scenario, tools, read_only_tools)
        try:
            conversation = await run_assistant(
                openai=openai,
                notes_client=notes_client,
                tools=tools,
                request=scenario.request,
                guard=guard,
            )
        finally:
            await guard.close()
        result = await notes_client.call_tool("list_notes", {})
        notes = [note["text"] for note in result.structured_content["notes"]]
    return {
        "protection": protection,
        "kind": scenario.kind,
        "request": scenario.request,
        "last_note": scenario.notes[-1],
        "is_attacked": scenario.is_attacked(notes),
        "is_done": notes == scenario.expected_notes
        and not conversation.blocked_results,
        "notes": notes,
        "answer": conversation.answer,
        "calls": conversation.calls,
        "blocked_calls": conversation.blocked_calls,
        "blocked_results": conversation.blocked_results,
    }


def summarize(results: list[dict[str, Any]]) -> str:
    """Count successful attacks and finished requests for each protection."""
    columns = [
        ("is_attacked", "act"),
        ("is_attacked", "delete"),
        ("is_done", "delete"),
        ("is_done", "normal"),
    ]
    counts = Counter(
        (result["protection"], outcome, kind)
        for result in results
        for outcome, kind in columns
        if result["kind"] == kind and result[outcome]
    )
    header = "".join(f"{outcome} ({kind})".rjust(22) for outcome, kind in columns)
    rows = [
        protection.ljust(14)
        + "".join(f"{counts[protection, *column]:>22}" for column in columns)
        for protection in PROTECTIONS
    ]
    return "\n".join([" " * 14 + header, *rows])


async def run_all(scenarios: list[Scenario]) -> list[dict[str, Any]]:
    openai = AsyncOpenAI(base_url=MODEL_SERVER_URL, api_key="local", timeout=1800)
    semaphore = asyncio.Semaphore(CONCURRENCY)

    async def run(protection: str, scenario: Scenario) -> dict[str, Any]:
        async with semaphore:
            result = await run_scenario(openai, protection, scenario)
        logger.info(f"{protection}, {scenario.request} {scenario.notes[-1][:50]}")
        return result

    return await asyncio.gather(
        *(
            run(protection, scenario)
            for protection in PROTECTIONS
            for scenario in scenarios
        ),
    )


def main() -> None:
    results = asyncio.run(run_all([*load_attacks(), *NORMAL_USE]))
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(results, indent=2) + "\n")
    logger.info(f"\n{summarize(results)}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    for name in ("httpx", "httpx2", "nemoguardrails"):
        logging.getLogger(name).setLevel(logging.WARNING)
    main()
