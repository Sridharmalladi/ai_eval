from pathlib import Path

from ai_eval.config import Settings
from ai_eval.knowledge import load_knowledge_cases, load_knowledge_runs
from ai_eval.main import create_app
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).parents[2] / "examples" / "knowledge"


def test_production_ingest_requires_token_and_redacts(tmp_path):
    case = load_knowledge_cases(FIXTURES / "cases.jsonl")[0][0]
    run = load_knowledge_runs(FIXTURES / "baseline.jsonl")[0].model_copy(
        update={"mode": "production"}
    )
    case = case.model_copy(update={"required_facts": ["person@example.com"]})
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}", ingest_token="test-token"
    )
    with TestClient(create_app(settings)) as client:
        body = {"case": case.model_dump(), "run": run.model_dump()}
        assert client.post("/api/v1/knowledge/ingest", json=body).status_code == 401
        response = client.post(
            "/api/v1/knowledge/ingest",
            json=body,
            headers={"Authorization": "Bearer test-token"},
        )
        assert response.status_code == 201
        result = client.get(
            "/api/v1/knowledge/monitor", headers={"Authorization": "Bearer test-token"}
        )
    assert result.json()["sample_size"] == 1
    assert result.json()["p95_latency_ms"] == 120
    assert result.json()["unknown_cost_count"] == 1
    assert "person@example.com" not in result.text
