from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

Status = Literal["pass", "fail", "error", "skipped"]


class TestCase(BaseModel):
    __test__ = False
    model_config = ConfigDict(extra="forbid")
    input: Any
    output: Any
    id: str | None = None
    schema_version: str = "1"


class CheckResult(BaseModel):
    metric: str
    status: Status
    reason: str = ""
    evidence: Any = None
    duration_ms: float = Field(default=0, ge=0)


class EvaluationResult(BaseModel):
    case_id: str | None = None
    status: Status
    checks: list[CheckResult] = Field(default_factory=list)
    error: str | None = None
    evaluator_version: str = "core-v1"

    @property
    def passed(self) -> bool:
        return self.status == "pass"
