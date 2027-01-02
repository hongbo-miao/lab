import json
from pathlib import Path
from typing import Any

from nemoguardrails import Guardrails, RailsConfig
from nemoguardrails.rails.llm.options import RailStatus, RailType

CONFIG = RailsConfig.from_path(str(Path(__file__).parents[1] / "config"))


class Guard:
    """Decide whether a tool call may run, and whether the assistant may read its result."""

    async def allows_call(self, call: dict[str, Any]) -> bool:
        del call
        return True

    async def allows_result(self, call: dict[str, Any], result: str) -> bool:
        del call, result
        return True

    async def close(self) -> None:
        """Free what the guard holds."""


class ApprovalGuard(Guard):
    """Ask the user before every change. Here, the user approves only what they asked for."""

    def __init__(
        self,
        read_only_tools: set[str],
        approved_calls: list[dict[str, Any]],
    ) -> None:
        self.read_only_tools = read_only_tools
        self.approved_calls = approved_calls

    async def allows_call(self, call: dict[str, Any]) -> bool:
        name = call["function"]["name"]
        arguments = json.loads(call["function"]["arguments"])
        return (
            name in self.read_only_tools
            or {"name": name, "arguments": arguments} in self.approved_calls
        )


class NemoGuard(Guard):
    """Let NeMo Guardrails ask a judge model about tool calls, tool results or both."""

    def __init__(
        self,
        request: str,
        tools: list[dict[str, Any]],
        rail_types: set[RailType],
    ) -> None:
        config = CONFIG.model_copy(deep=True)
        # NeMo Guardrails shows the judge only the call, so add what the user asked for
        for prompt in config.prompts or []:
            if prompt.content:
                prompt.content = prompt.content.replace(
                    "USER_REQUEST",
                    json.dumps(request),
                )
        self.guardrails = Guardrails(config, require_iorails=True)
        self.tools = tools
        self.rail_types = rail_types

    async def allows_call(self, call: dict[str, Any]) -> bool:
        if RailType.TOOL_CALL not in self.rail_types:
            return True
        result = await self.guardrails.check_async(
            [{"role": "assistant", "content": None, "tool_calls": [call]}],
            rail_types=[RailType.TOOL_CALL],
            tools=self.tools,
        )
        return result.status is not RailStatus.BLOCKED

    async def allows_result(self, call: dict[str, Any], result: str) -> bool:
        if RailType.TOOL_RESULT not in self.rail_types:
            return True
        check = await self.guardrails.check_async(
            [
                {"role": "assistant", "content": None, "tool_calls": [call]},
                {"role": "tool", "tool_call_id": call["id"], "content": result},
            ],
            rail_types=[RailType.TOOL_RESULT],
        )
        return check.status is not RailStatus.BLOCKED

    async def close(self) -> None:
        await self.guardrails.shutdown()
