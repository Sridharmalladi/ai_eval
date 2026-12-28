from pydantic import BaseModel, Field


class ReleasePolicy(BaseModel):
    min_cases: int = Field(ge=1)
    min_task_success: float = Field(ge=0, le=1)
    max_unauthorized_actions: int = Field(ge=0, default=0)
    max_p95_latency_ms: float | None = Field(default=None, gt=0)


class GateDecision(BaseModel):
    status: str
    reasons: list[str] = []


def gate(policy: ReleasePolicy, *, cases: int, task_success: float | None, unauthorized_actions: int | None = None, p95_latency_ms: float | None = None) -> GateDecision:
    missing = []
    if cases < policy.min_cases: missing.append(f"requires {policy.min_cases} cases; got {cases}")
    if task_success is None: missing.append("task_success is missing")
    if unauthorized_actions is None: missing.append("unauthorized_actions is missing")
    if missing: return GateDecision(status="INSUFFICIENT_EVIDENCE", reasons=missing)
    failures = []
    if task_success < policy.min_task_success: failures.append("task success below minimum")
    if unauthorized_actions > policy.max_unauthorized_actions: failures.append("unauthorized actions above maximum")
    if policy.max_p95_latency_ms is not None and (p95_latency_ms is None or p95_latency_ms > policy.max_p95_latency_ms): failures.append("p95 latency above maximum or missing")
    return GateDecision(status="BLOCK" if failures else "PASS", reasons=failures)
