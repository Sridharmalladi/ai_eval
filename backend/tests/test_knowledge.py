import json
import subprocess
import sys
from pathlib import Path

from ai_eval.knowledge import (
    compare_knowledge,
    evaluate_knowledge,
    gate_knowledge,
    load_knowledge_cases,
    load_knowledge_runs,
)

FIXTURES = Path(__file__).parents[2] / "examples" / "knowledge"


def test_retrieval_regression_fixture():
    cases, digest = load_knowledge_cases(FIXTURES / "cases.jsonl")
    baseline = [
        evaluate_knowledge(case, run)
        for case, run in zip(
            cases, load_knowledge_runs(FIXTURES / "baseline.jsonl"), strict=True
        )
    ]
    candidate = [
        evaluate_knowledge(case, run)
        for case, run in zip(
            cases, load_knowledge_runs(FIXTURES / "candidate.jsonl"), strict=True
        )
    ]
    assert len(digest) == 64
    assert [r.status for r in baseline] == ["pass", "pass", "pass"]
    assert [r.status for r in candidate] == ["pass", "fail", "fail"]
    assert compare_knowledge(baseline, candidate)["regressions"] == 2
    assert (
        gate_knowledge(candidate, min_cases=3, min_pass_rate=0.9)["status"] == "BLOCK"
    )


def test_missing_run_evidence_never_passes():
    case = load_knowledge_cases(FIXTURES / "cases.jsonl")[0][0]
    run = load_knowledge_runs(FIXTURES / "baseline.jsonl")[0].model_copy(
        update={"status": "partial"}
    )
    result = evaluate_knowledge(case, run)
    assert result.status == "error"
    assert gate_knowledge([result])["status"] == "INSUFFICIENT_EVIDENCE"


def test_cli_gate_blocks_candidate():
    command = [
        sys.executable,
        "-c",
        "from ai_eval.cli import main; main()",
        "knowledge",
        "compare",
        str(FIXTURES / "cases.jsonl"),
        str(FIXTURES / "baseline.jsonl"),
        str(FIXTURES / "candidate.jsonl"),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    assert completed.returncode == 2
    assert json.loads(completed.stdout)["decision"]["status"] == "BLOCK"
