from pathlib import Path

from ai_eval.knowledge import load_knowledge_cases, load_knowledge_runs
from ai_eval.main import create_app
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).parents[2] / "examples" / "knowledge"


def test_knowledge_comparison_api():
    cases, _ = load_knowledge_cases(FIXTURES / "cases.jsonl")
    body = {
        "cases": [c.model_dump() for c in cases],
        "baseline": [
            r.model_dump() for r in load_knowledge_runs(FIXTURES / "baseline.jsonl")
        ],
        "candidate": [
            r.model_dump() for r in load_knowledge_runs(FIXTURES / "candidate.jsonl")
        ],
    }
    with TestClient(create_app()) as client:
        response = client.post("/api/v1/knowledge/compare", json=body)
    assert response.status_code == 200
    assert response.json()["comparison"]["regressions"] == 2
    assert response.json()["decision"]["status"] == "BLOCK"
