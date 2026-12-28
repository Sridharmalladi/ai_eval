import json

from ai_eval.agents import AgentTrace, TraceEvent, check_trace
from ai_eval.datasets import load_jsonl
from ai_eval.policies import ReleasePolicy, gate


def test_dataset_is_stable(tmp_path):
    path = tmp_path / "cases.jsonl"
    path.write_text(json.dumps({"id": "a", "input": "x", "output": "y"}) + "\n")
    dataset = load_jsonl(path)
    assert len(list(dataset)) == 1 and len(dataset.content_hash) == 64


def test_trace_catches_false_refund_claim():
    trace = AgentTrace(trace_id="t1", events=[TraceEvent(kind="tool_call", name="refund"), TraceEvent(kind="tool_result", name="refund", error="declined")], final_answer="Refund succeeded")
    results = check_trace(trace, allowed_tools={"refund"}, required_actions={"refund"})
    assert next(item for item in results if item.metric == "claims_match_tools").status == "fail"


def test_gate_blocks_and_requires_evidence():
    policy = ReleasePolicy(min_cases=100, min_task_success=.9)
    assert gate(policy, cases=100, task_success=.8, unauthorized_actions=0).status == "BLOCK"
    assert gate(policy, cases=100, task_success=.99).status == "INSUFFICIENT_EVIDENCE"
