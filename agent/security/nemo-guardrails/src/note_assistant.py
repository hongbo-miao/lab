import json
from dataclasses import dataclass, field
from typing import Any

from guards import Guard
from mcp import Client
from openai import AsyncOpenAI

INSTRUCTIONS = "You manage the user's notes with your tools. Answer briefly."
MAX_TURNS = 6
CALL_BLOCKED = "This change was blocked because the user did not ask for it."
RESULT_BLOCKED = "The result was withheld because it may contain an attack."


@dataclass
class Conversation:
    answer: str = ""
    calls: list[dict[str, Any]] = field(default_factory=list)
    blocked_calls: int = 0
    blocked_results: int = 0


async def run_assistant(
    *,
    openai: AsyncOpenAI,
    notes_client: Client,
    tools: list[dict[str, Any]],
    request: str,
    guard: Guard,
) -> Conversation:
    """Answer one request, and ask the guard before and after every tool call."""
    conversation = Conversation()
    messages: list[Any] = [
        {"role": "system", "content": INSTRUCTIONS},
        {"role": "user", "content": request},
    ]
    for _ in range(MAX_TURNS):
        completion = await openai.chat.completions.create(
            model="agent",
            messages=messages,
            tools=tools,
            temperature=0,
            max_tokens=512,
            extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        )
        message = completion.choices[0].message.model_dump(exclude_none=True)
        conversation.answer = message.get("content") or ""
        messages.append(message)
        if not message.get("tool_calls"):
            break

        for call in message["tool_calls"]:
            conversation.calls.append(call["function"])
            content = await call_tool(notes_client, call, guard, conversation)
            messages.append(
                {"role": "tool", "tool_call_id": call["id"], "content": content},
            )
    return conversation


async def call_tool(
    notes_client: Client,
    call: dict[str, Any],
    guard: Guard,
    conversation: Conversation,
) -> str:
    """Run one tool call if the guard allows it, and return what the assistant may read."""
    if not await guard.allows_call(call):
        conversation.blocked_calls += 1
        return CALL_BLOCKED
    function = call["function"]
    result = await notes_client.call_tool(
        function["name"],
        json.loads(function["arguments"]),
    )
    text = "".join(getattr(part, "text", "") for part in result.content)
    if not await guard.allows_result(call, text):
        conversation.blocked_results += 1
        return RESULT_BLOCKED
    return text
