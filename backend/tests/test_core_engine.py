import asyncio

from ai_eval import TestCase, evaluate, evaluate_async, evaluate_batch
from ai_eval.core import CheckResult
from ai_eval.metrics import Exact, JsonSchema, NumericTolerance, RequiredFields


def test_core_metrics_and_explicit_failure_states():
    case = TestCase(id="order-1", input="status", output='{"status":"shipped"}')
    result = evaluate(case, [JsonSchema({"type": "object", "required": ["status"]})])
    assert result.status == "pass"
    assert evaluate(TestCase(input="", output="x"), [Exact("y")]).status == "fail"
    assert evaluate(TestCase(input="", output="x"), []).status == "skipped"


def test_numeric_and_required_fields():
    case = TestCase(input="", output={"score": 0.99})
    assert evaluate(case, [RequiredFields(["score"])]).status == "pass"
    assert (
        evaluate(TestCase(input="", output=0.99), [NumericTolerance(0.99, 0.01)]).status
        == "pass"
    )


def test_async_and_batch():
    async def run():
        cases = [TestCase(id=str(i), input="", output=i) for i in range(2)]
        results = await evaluate_batch(cases, [Exact(0)])
        return await evaluate_async(cases[0], [Exact(0)]), results

    one, many = asyncio.run(run())
    assert one.status == "pass" and [item.status for item in many] == ["pass", "fail"]


def test_metric_errors_and_async_contract():
    class Broken:
        def check(self, case):
            raise ValueError("metric failed")

    class AsyncMetric:
        async def check(self, case):
            return CheckResult(metric="async", status="pass")

    case = TestCase(input="question", output="answer")
    assert evaluate(case, [Broken()]).status == "error"
    assert evaluate(case, [AsyncMetric()]).status == "error"
    assert asyncio.run(evaluate_async(case, [AsyncMetric()])).status == "pass"
