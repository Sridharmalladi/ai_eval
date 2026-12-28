import json
from typing import Any

from ai_eval.core.models import CheckResult, TestCase


class JsonSchema:
    def __init__(self, schema: dict[str, Any]):
        self.schema = schema

    def check(self, case: TestCase) -> CheckResult:
        try:
            value = json.loads(case.output) if isinstance(case.output, str) else case.output
            required = self.schema.get("required", [])
            if self.schema.get("type") == "object" and not isinstance(value, dict):
                raise ValueError("output is not an object")
            missing = [key for key in required if key not in value]
            if missing:
                raise ValueError(f"missing required fields: {', '.join(missing)}")
            return CheckResult(metric="json_schema", status="pass", reason="Output matches the required schema.")
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            return CheckResult(metric="json_schema", status="fail", reason=str(exc))


class Exact:
    def __init__(self, expected: Any):
        self.expected = expected

    def check(self, case: TestCase) -> CheckResult:
        actual = case.output
        ok = actual == self.expected
        return CheckResult(metric="exact", status="pass" if ok else "fail", reason="Value matches." if ok else "Value differs.", evidence=actual)


class NumericTolerance:
    def __init__(self, expected: float, absolute: float = 1e-6):
        self.expected, self.absolute = expected, absolute

    def check(self, case: TestCase) -> CheckResult:
        try:
            actual = float(case.output)
            ok = abs(actual - self.expected) <= self.absolute
            return CheckResult(metric="numeric_tolerance", status="pass" if ok else "fail", reason=f"Expected {self.expected} ± {self.absolute}; got {actual}.")
        except (TypeError, ValueError) as exc:
            return CheckResult(metric="numeric_tolerance", status="error", reason=str(exc))


class RequiredFields:
    def __init__(self, fields: list[str]):
        self.fields = fields

    def check(self, case: TestCase) -> CheckResult:
        value = case.output if isinstance(case.output, dict) else {}
        missing = [field for field in self.fields if field not in value]
        return CheckResult(metric="required_fields", status="fail" if missing else "pass", reason=f"Missing: {', '.join(missing)}" if missing else "All required fields are present.")
