"""Backend tests using the real Case 1 evidence file."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app

SCENARIO_PATH = next(
    (
        parent / "data" / "scenarios" / "case_01" / "case_01_evidence.json"
        for parent in Path(__file__).resolve().parents
        if (
            parent / "data" / "scenarios" / "case_01" / "case_01_evidence.json"
        ).is_file()
    ),
    None,
)


def load_case_one():
    assert SCENARIO_PATH is not None
    contents = SCENARIO_PATH.read_text(encoding="utf-8-sig")
    try:
        events = json.loads(contents)
    except json.JSONDecodeError:
        events = [json.loads(line) for line in contents.splitlines() if line.strip()]
    if not isinstance(events, list):
        events = [events]
    records = [
        {
            "id": f"EVENT-{index}",
            "type": "windows-event",
            "text": json.dumps(event),
        }
        for index, event in enumerate(events, start=1)
    ]

    return {
        "id": "case_01",
        "version": "1.0",
        "title": "Endpoint Script Execution Alert",
        "evidence": records,
    }


def test_health_and_openapi():
    with TestClient(create_app()) as client:
        response = client.get("/health")

        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

        schema = client.get("/openapi.json")

        assert schema.status_code == 200
        assert {"/health", "/investigate", "/sessions"} <= set(schema.json()["paths"])


@pytest.mark.skipif(SCENARIO_PATH is None, reason="Case 1 evidence is not available")
def test_case_one_real_evidence_is_labelled_suspicious():
    case_data = load_case_one()

    with TestClient(create_app()) as client:
        response = client.post("/investigate", json=case_data)

    assert response.status_code == 200
    assert response.json()["case_id"] == "case_01"
    assert response.json()["label"] == "suspicious"
    assert response.json()["prototype"] == "fixed-rule-v2"

    print(response.json())
