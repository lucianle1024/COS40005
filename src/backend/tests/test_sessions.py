import json
from concurrent.futures import ThreadPoolExecutor
from threading import Event, Lock
from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest

from app.db.repositories import Sessions
from app.main import create_app


@pytest.fixture(autouse=True)
def case_evidence(tmp_path, monkeypatch):
    evidence_path = tmp_path / "case_01_evidence.json"
    records = [{"Message": f"Synthetic event {index}"} for index in range(1, 40)]
    records[1]["Message"] = r"Registry path \Winlogon"
    records[38]["Message"] = "powershell.exe -NoProfile"
    evidence_path.write_text(
        "\n".join(json.dumps(record) for record in records),
        encoding="utf-8",
    )
    monkeypatch.setattr("app.api.sessions.CASE_PATH", evidence_path)


@pytest.mark.parametrize("mode", ["A", "C"])
def test_human_session_lifecycle(tmp_path, mode):
    db = tmp_path / "sessions.sqlite3"
    with TestClient(create_app(db)) as client:
        assert client.get("/sessions/missing").status_code == 404
        response = client.post("/sessions", json={
            "case_id": "case_01", "case_version": "1.0", "mode": mode,
        })
        assert response.status_code == 201
        session = response.json()
        assert session["status"] == "active" and session["started_at"]
        url = "/sessions/" + session["id"]
        assert client.post(url + "/draft", json={"reasoning": "Partial"}).status_code == 200
        assert client.post(url + "/finalise", json={"reasoning": "Partial"}).status_code == 422
        assert client.post(url + "/finalise", json={
            "reasoning": "Checked evidence", "evidence_ids": ["E99"],
        }).status_code == 422
        assert client.get(url).json()["findings"]["reasoning"] == "Partial"
        findings = {"reasoning": "Firewall rule added", "evidence_ids": ["EVENT-39"]}
        final = client.post(url + "/finalise", json=findings)
        assert final.status_code == 200
        assert final.json()["status"] == "finalised" and final.json()["completed_at"]
        assert client.post(url + "/draft", json=findings).status_code == 409
        assert client.post(url + "/finalise", json=findings).status_code == 409
    with TestClient(create_app(db)) as reopened:
        assert reopened.get(url).json() == final.json()


def test_ai_only_saves_condition_b_model_report(tmp_path, monkeypatch):
    report = {
        "scenario_id": "case_01",
        "scenario_version": "1.0",
        "condition": "B",
        "model": "mistral:7b",
        "prompt_version": "condition-b-v2",
        "run_duration_ms": 1234,
        "summary": "Synthetic report summary.",
        "reported_iocs": [
            {
                "type": "sha1",
                "value": "a" * 40,
                "evidence_ids": ["EVENT-1"],
                "confidence": "Low",
            }
        ],
        "timeline": [],
        "recommended_actions": [],
    }

    def analyze(scenario, *, model):
        assert scenario.id == "case_01"
        assert model == "mistral:7b"
        return SimpleNamespace(model_dump=lambda: report)

    monkeypatch.setattr("app.api.sessions.analyze_condition_b", analyze)
    with TestClient(create_app(tmp_path / "sessions.sqlite3")) as client:
        assert client.post("/sessions", json={
            "case_id": "case_01", "case_version": "unknown", "mode": "B",
        }).status_code == 404
        session = client.post("/sessions", json={
            "case_id": "case_01", "case_version": "1.0", "mode": "B",
        }).json()
        url = "/sessions/" + session["id"]
        assert client.post(url + "/draft", json={}).status_code == 409
        assert client.post(url + "/finalise", json={
            "reasoning": "Firewall rule added", "evidence_ids": ["EVENT-39"],
        }).status_code == 409
        result = client.post(url + "/complete-ai")
        assert result.status_code == 200
        assert result.json()["findings"] == report
        assert result.json()["status"] == "finalised"
        assert client.post(url + "/complete-ai").status_code == 409


def test_ai_only_reports_local_model_unavailable(tmp_path, monkeypatch):
    def analyze(scenario, *, model):
        raise RuntimeError("Cannot connect to Ollama")

    monkeypatch.setattr("app.api.sessions.analyze_condition_b", analyze)
    with TestClient(create_app(tmp_path / "sessions.sqlite3")) as client:
        session = client.post("/sessions", json={
            "case_id": "case_01", "case_version": "1.0", "mode": "B",
        }).json()

        response = client.post(f"/sessions/{session['id']}/complete-ai")

        assert response.status_code == 503
        assert "Ollama" in response.json()["detail"]


def test_concurrent_ai_completion_runs_the_model_once(tmp_path, monkeypatch):
    report = {
        "scenario_id": "case_01",
        "scenario_version": "1.0",
        "condition": "B",
        "model": "mistral:7b",
        "prompt_version": "condition-b-v2",
        "run_duration_ms": 1234,
        "summary": "Synthetic report summary.",
        "reported_iocs": [],
        "timeline": [],
        "recommended_actions": [],
    }
    model_started = Event()
    second_request_read_session = Event()
    release_model = Event()
    call_lock = Lock()
    calls = 0
    reads = 0
    read_lock = Lock()

    def analyze(scenario, *, model):
        nonlocal calls
        with call_lock:
            calls += 1
        model_started.set()
        assert release_model.wait(5)
        return SimpleNamespace(model_dump=lambda: report)

    monkeypatch.setattr("app.api.sessions.analyze_condition_b", analyze)
    original_get = Sessions.get

    def tracked_get(store, session_id):
        nonlocal reads
        with read_lock:
            reads += 1
            if reads == 3:
                second_request_read_session.set()
        return original_get(store, session_id)

    monkeypatch.setattr(Sessions, "get", tracked_get)
    with TestClient(create_app(tmp_path / "sessions.sqlite3")) as client:
        session = client.post("/sessions", json={
            "case_id": "case_01", "case_version": "1.0", "mode": "B",
        }).json()
        url = f"/sessions/{session['id']}/complete-ai"
        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(client.post, url)
            assert model_started.wait(5)
            second = executor.submit(client.post, url)
            assert second_request_read_session.wait(5)
            release_model.set()
            responses = [first.result(timeout=10), second.result(timeout=10)]

    assert calls == 1
    assert [response.status_code for response in responses] == [200, 200]
    assert responses[0].json()["findings"] == report
    assert responses[1].json()["findings"] == report


def test_condition_b_rejects_hosted_model_configuration(tmp_path, monkeypatch):
    monkeypatch.setenv("SOC_CONDITION_B_MODEL", "gemini-3.5-flash-lite")

    with pytest.raises(ValueError, match="local Ollama models"):
        create_app(tmp_path / "sessions.sqlite3")


def test_advice_is_scoped_to_the_combined_session_and_its_case_records(tmp_path):
    with TestClient(create_app(tmp_path / "sessions.sqlite3")) as client:
        case = client.get("/sessions/case-01").json()
        records = {record["id"]: record["text"] for record in case["evidence"]}
        for mode in ("A", "B", "C"):
            session = client.post("/sessions", json={
                "case_id": case["id"], "case_version": case["version"], "mode": mode,
            }).json()
            response = client.get(f"/sessions/{session['id']}/advice")
            if mode != "C":
                assert response.status_code == 403
                continue
            assert response.status_code == 200
            payload = response.json()
            claims = {claim["id"]: claim for claim in payload["claims"]}
            assert payload["metadata"]["model"] == "fixed-rule-v2"
            assert set(claims) == {"powershell", "registry"}
            for claim in claims.values():
                assert 1 <= len(set(claim["evidence_ids"])) == len(claim["evidence_ids"]) <= 3
                assert set(claim["evidence_ids"]) <= records.keys()
            for record_id in claims["powershell"]["evidence_ids"]:
                assert "powershell.exe" in records[record_id].lower()
            assert client.get(f"/sessions/{session['id']}").json()["status"] == "active"


def test_reopening_same_attempt_keeps_start_time(tmp_path):
    with TestClient(create_app(tmp_path / "sessions.sqlite3")) as client:
        case = client.get("/sessions/case-01")
        assert case.status_code == 200
        assert len(case.json()["evidence"]) > 0
        request = {
            "case_id": case.json()["id"], "case_version": case.json()["version"],
            "mode": "A", "attempt_key": "b50472b4-4840-4eaf-aac0-9d4f95a0f158",
        }
        first = client.post("/sessions", json=request)
        second = client.post("/sessions", json=request)
        assert first.status_code == second.status_code == 201
        assert first.json() == second.json()
