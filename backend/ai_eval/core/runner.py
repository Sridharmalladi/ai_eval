import asyncio
import inspect
from collections.abc import Iterable, Sequence

from .models import CheckResult, EvaluationResult, TestCase


def evaluate(case: TestCase, metrics: Sequence[object] = ()) -> EvaluationResult:
    checks: list[CheckResult] = []
    try:
        for metric in metrics:
            check = metric.check(case)
            if inspect.isawaitable(check):
                raise TypeError("async metric used with evaluate; use evaluate_async")
            checks.append(check if isinstance(check, CheckResult) else CheckResult.model_validate(check))
    except Exception as exc:  # noqa: BLE001 — metric failures become explicit errors
        return EvaluationResult(case_id=case.id, status="error", checks=checks, error=str(exc))
    status = "fail" if any(c.status == "fail" for c in checks) else "error" if any(c.status == "error" for c in checks) else "pass"
    if not checks or all(c.status == "skipped" for c in checks):
        status = "skipped"
    return EvaluationResult(case_id=case.id, status=status, checks=checks)


async def evaluate_async(case: TestCase, metrics: Sequence[object] = ()) -> EvaluationResult:
    checks = []
    try:
        for metric in metrics:
            check = metric.check(case)
            check = await check if inspect.isawaitable(check) else check
            checks.append(check if isinstance(check, CheckResult) else CheckResult.model_validate(check))
    except Exception as exc:  # noqa: BLE001 — metric failures become explicit errors
        return EvaluationResult(case_id=case.id, status="error", checks=checks, error=str(exc))
    status = "fail" if any(c.status == "fail" for c in checks) else "error" if any(c.status == "error" for c in checks) else "pass"
    if not checks or all(c.status == "skipped" for c in checks):
        status = "skipped"
    return EvaluationResult(case_id=case.id, status=status, checks=checks)


async def evaluate_batch(cases: Iterable[TestCase], metrics: Sequence[object] = ()) -> list[EvaluationResult]:
    return await asyncio.gather(*(evaluate_async(case, metrics) for case in cases))
