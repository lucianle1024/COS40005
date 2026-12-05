"""Backend tests using the real Case 1 evidence file."""

import pytest
from fastapi.testclient import TestClient

from app.api.sessions import CASE_PATH
from app.main import create_app

SCENARIO_PATH = CASE_PATH


def test_health_and_openapi():
    with TestClient(create_app()) as client:
        response = client.get("/health")

        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

        schema = client.get("/openapi.json")

        assert schema.status_code == 200
        assert {"/health", "/investigate", "/sessions"} <= set(schema.json()["paths"])


@pytest.mark.skipif(not SCENARIO_PATH.is_file(), reason="Case 1 evidence is not available")
def test_case_one_real_evidence_is_labelled_suspicious(tmp_path, monkeypatch):
    monkeypatch.setattr("app.api.sessions.CASE_PATH", SCENARIO_PATH)
    with TestClient(create_app(tmp_path / "assessment.sqlite3")) as client:
        case_response = client.get("/sessions/case-01")
        assert case_response.status_code == 200
        response = client.post("/investigate", json=case_response.json())

    assert response.status_code == 200
    assert response.json()["case_id"] == "case_01"
    assert response.json()["label"] == "suspicious"
    assert response.json()["prototype"] == "fixed-rule-v2"
