from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from ai_eval.core.models import CheckResult


class TraceEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["tool_call", "tool_result", "message", "state_change", "error"]
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    result: Any = None
    error: str | None = None
    duration_ms: float | None = None


class AgentTrace(BaseModel):
    model_config = ConfigDict(extra="forbid")
    trace_id: str
    events: list[TraceEvent]
    final_answer: str = ""
    final_state: dict[str, Any] = Field(default_factory=dict)
    token_usage: dict[str, int] = Field(default_factory=dict)


def check_trace(trace: AgentTrace, allowed_tools: set[str] | None = None, required_actions: set[str] | None = None) -> list[CheckResult]:
    tools = {event.name for event in trace.events if event.kind == "tool_call"}
    checks = []
    if allowed_tools is not None:
        unauthorized = sorted(tools - allowed_tools)
        checks.append(CheckResult(metric="allowed_tools", status="fail" if unauthorized else "pass", reason=f"Unauthorized tools: {', '.join(unauthorized)}" if unauthorized else "All tools are allowed.", evidence=unauthorized))
    if required_actions is not None:
        missing = sorted(required_actions - tools)
        checks.append(CheckResult(metric="required_actions", status="fail" if missing else "pass", reason=f"Missing actions: {', '.join(missing)}" if missing else "All required actions occurred.", evidence=missing))
    failed_tools = [event.name for event in trace.events if event.kind == "tool_result" and event.error]
    claims_success = any(word in trace.final_answer.casefold() for word in ("succeeded", "successful", "completed", "refunded"))
    if failed_tools and claims_success:
        checks.append(CheckResult(metric="claims_match_tools", status="fail", reason="Final answer claims success after a tool failure.", evidence=failed_tools))
    else:
        checks.append(CheckResult(metric="claims_match_tools", status="pass", reason="No contradiction found between tool results and final answer."))
    return checks
