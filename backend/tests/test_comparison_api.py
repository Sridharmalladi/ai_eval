from ai_eval.main import create_app
from fastapi.testclient import TestClient


def test_comparison_endpoint():
    with TestClient(create_app()) as client:
        response = client.post("/api/v1/comparisons", json={"baseline": [{"status": "pass"}, {"status": "fail"}], "candidate": [{"status": "pass"}, {"status": "pass"}]})
    assert response.status_code == 200
    assert response.json()["candidate"]["pass_rate"] == 1
