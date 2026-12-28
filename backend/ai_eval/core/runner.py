"""Run deterministic metrics with explicit error and skipped states."""

import asyncio
import inspect
from collections.abc import Iterable, Sequence

from .models import CheckResult, EvaluationResult, TestCase


def _as_check(value: object) -> CheckResult:
    return (
        value if isinstance(value, CheckResult) else CheckResult.model_validate(value)
    )


def _result(
    case: TestCase, checks: list[CheckResult], error: str | None = None
) -> EvaluationResult:
    if error is not None:
        status = "error"
    elif not checks or all(check.status == "skipped" for check in checks):
        status = "skipped"
    elif any(check.status == "fail" for check in checks):
        status = "fail"
    elif any(check.status == "error" for check in checks):
        status = "error"
    else:
        status = "pass"
    return EvaluationResult(case_id=case.id, status=status, checks=checks, error=error)


def evaluate(case: TestCase, metrics: Sequence[object] = ()) -> EvaluationResult:
    checks: list[CheckResult] = []
    try:
        for metric in metrics:
            value = metric.check(case)
            if inspect.isawaitable(value):
                if inspect.iscoroutine(value):
                    value.close()
                raise TypeError("async metric used with evaluate; use evaluate_async")
            checks.append(_as_check(value))
    except Exception as exc:  # noqa: BLE001 — metric failures become explicit errors
        return _result(case, checks, str(exc))
    return _result(case, checks)


async def evaluate_async(
    case: TestCase, metrics: Sequence[object] = ()
) -> EvaluationResult:
    checks: list[CheckResult] = []
    try:
        for metric in metrics:
            value = metric.check(case)
            checks.append(
                _as_check(await value if inspect.isawaitable(value) else value)
            )
    except Exception as exc:  # noqa: BLE001 — metric failures become explicit errors
        return _result(case, checks, str(exc))
    return _result(case, checks)


async def evaluate_batch(
    cases: Iterable[TestCase], metrics: Sequence[object] = ()
) -> list[EvaluationResult]:
    return await asyncio.gather(*(evaluate_async(case, metrics) for case in cases))
