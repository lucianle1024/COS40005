import json
import subprocess
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier, Event, Lock
from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest

import app.api.sessions as sessions_api
from app.config import Settings
from app.domain.types import Mode
from app.main import create_app


def test_concurrent_session_initialization_upgrades_legacy_schema(tmp_path):
    database_path = tmp_path / "sessions.sqlite3"
    with sqlite3.connect(database_path) as db:
        db.execute("""CREATE TABLE investigation_sessions (
            id TEXT PRIMARY KEY, case_id TEXT NOT NULL, case_version TEXT NOT NULL,
            mode TEXT NOT NULL, status TEXT NOT NULL, started_at TEXT NOT NULL,
            completed_at TEXT, findings TEXT
        )""")

    workers = 8
    ready = Barrier(workers)

    def open_session(index):
        ready.wait(timeout=5)
        store = sessions_api.Sessions(database_path)
        return store.open(f"case_{index}", "1.0", Mode.HUMAN)

    with ThreadPoolExecutor(max_workers=workers) as executor:
        opened = list(executor.map(open_session, range(workers)))

    assert len(opened) == workers
    assert all(session["ai_advice"] is None for session in opened)
    assert all(session["ai_metadata"] is None for session in opened)


def test_finds_7zip_in_standard_windows_install_location(tmp_path, monkeypatch):
    executable = tmp_path / "Program Files" / "7-Zip" / "7z.exe"
    executable.parent.mkdir(parents=True)
    executable.touch()
    monkeypatch.setenv("CASE_7Z_PATH", "")
    monkeypatch.setenv("ProgramFiles", str(tmp_path / "Program Files"))
    monkeypatch.delenv("ProgramFiles(x86)", raising=False)
    monkeypatch.setattr(sessions_api.shutil, "which", lambda _command: None)

    assert sessions_api._seven_zip_executable() == str(executable)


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
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "prompt_version": "condition-b-v4",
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

    def analyze(scenario, *, model, provider):
        assert scenario.id == "case_01"
        assert model == "nvidia/nemotron-3-ultra-550b-a55b:free"
        assert provider == "openrouter"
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
        repeated = client.post(url + "/complete-ai")
        assert repeated.status_code == 200
        assert repeated.json() == result.json()


def test_condition_b_smoke_test_is_separate_and_limited_to_one_record(
    tmp_path,
    monkeypatch,
):
    report = {
        "scenario_id": sessions_api.CASE_B_DEMO_ID,
        "scenario_version": sessions_api.CASE_B_DEMO_VERSION,
        "condition": "B",
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "prompt_version": "condition-b-v4",
        "run_duration_ms": 1234,
        "summary": "Smoke-test report.",
        "reported_iocs": [],
        "timeline": [],
        "recommended_actions": [],
    }

    def analyze(scenario, *, model, provider):
        assert scenario.id == sessions_api.CASE_B_DEMO_ID
        assert scenario.version == sessions_api.CASE_B_DEMO_VERSION
        assert len(scenario.evidence) == 1
        assert model == "nvidia/nemotron-3-ultra-550b-a55b:free"
        assert provider == "openrouter"
        return SimpleNamespace(model_dump=lambda: report)

    monkeypatch.setattr("app.api.sessions.analyze_condition_b", analyze)
    with TestClient(create_app(tmp_path / "sessions.sqlite3")) as client:
        full_case = client.get("/sessions/case-01").json()
        demo_response = client.get("/sessions/case-01-b-demo")

        assert demo_response.status_code == 200
        demo_case = demo_response.json()
        assert demo_case["id"] == sessions_api.CASE_B_DEMO_ID
        assert demo_case["version"] == sessions_api.CASE_B_DEMO_VERSION
        assert len(demo_case["evidence"]) == 1
        assert len(full_case["evidence"]) == 39
        assert demo_case["evidence"] == full_case["evidence"][:1]
        assert client.post("/sessions", json={
            "case_id": sessions_api.CASE_B_DEMO_ID,
            "case_version": sessions_api.CASE_B_DEMO_VERSION,
            "mode": "A",
        }).status_code == 400
        session_response = client.post("/sessions", json={
            "case_id": sessions_api.CASE_B_DEMO_ID,
            "case_version": sessions_api.CASE_B_DEMO_VERSION,
            "mode": "B",
        })
        assert session_response.status_code == 201
        session_id = session_response.json()["id"]

        result = client.post(f"/sessions/{session_id}/complete-ai")

    assert result.status_code == 200
    assert result.json()["findings"] == report


def test_case_02_condition_b_smoke_test_is_limited_to_one_archive_record(
    tmp_path,
    monkeypatch,
):
    evidence_path = tmp_path / "missing-case-02-evidence.json"
    archive_path = tmp_path / "case_02_data.7z"
    archive_path.touch()
    monkeypatch.setitem(
        sessions_api.CASE_CATALOG,
        sessions_api.CASE_02_B_DEMO_ID,
        {
            "title": "Case 2 Condition B smoke test (one record)",
            "evidence_path": evidence_path,
            "archive_path": archive_path,
            "evidence_file": "case_02_evidence.json",
            "evidence_limit": 1,
        },
    )
    monkeypatch.setattr(sessions_api, "_seven_zip_executable", lambda: "7z")
    archive_records = [
        {"EventID": 4769, "SourceName": "Security"},
        {"EventID": 4624, "SourceName": "Security"},
    ]
    monkeypatch.setattr(
        sessions_api.subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args=args[0],
            returncode=0,
            stdout=json.dumps(archive_records).encode(),
            stderr=b"",
        ),
    )
    report = {
        "scenario_id": sessions_api.CASE_02_B_DEMO_ID,
        "scenario_version": sessions_api.CASE_B_DEMO_VERSION,
        "condition": "B",
        "model": "gemini-3.5-flash-lite",
        "prompt_version": "condition-b-v4",
        "run_duration_ms": 1000,
        "summary": "Case 2 smoke-test report.",
        "reported_iocs": [],
        "timeline": [],
        "recommended_actions": [],
    }

    def analyze(scenario, *, model, provider):
        assert scenario.id == sessions_api.CASE_02_B_DEMO_ID
        assert len(scenario.evidence) == 1
        assert provider == "openrouter"
        return SimpleNamespace(model_dump=lambda: report)

    monkeypatch.setattr("app.api.sessions.analyze_condition_b", analyze)
    with TestClient(create_app(tmp_path / "case-02-smoke.sqlite3")) as client:
        case_response = client.get(
            f"/sessions/cases/{sessions_api.CASE_02_B_DEMO_ID}"
        )
        assert case_response.status_code == 200
        assert case_response.json()["version"] == sessions_api.CASE_B_DEMO_VERSION
        assert len(case_response.json()["evidence"]) == 1

        session_response = client.post("/sessions", json={
            "case_id": sessions_api.CASE_02_B_DEMO_ID,
            "case_version": sessions_api.CASE_B_DEMO_VERSION,
            "mode": "B",
        })
        assert session_response.status_code == 201
        result = client.post(
            f"/sessions/{session_response.json()['id']}/complete-ai"
        )

    assert result.status_code == 200
    assert result.json()["findings"] == report


def test_ai_only_reports_provider_unavailable(tmp_path, monkeypatch):
    def analyze(scenario, *, model, provider):
        raise RuntimeError("OpenRouter request failed with HTTP 429")

    monkeypatch.setattr("app.api.sessions.analyze_condition_b", analyze)
    with TestClient(create_app(tmp_path / "sessions.sqlite3")) as client:
        session = client.post("/sessions", json={
            "case_id": "case_01", "case_version": "1.0", "mode": "B",
        }).json()

        response = client.post(f"/sessions/{session['id']}/complete-ai")

        assert response.status_code == 503
        assert "OpenRouter" in response.json()["detail"]


def test_ai_only_reports_openrouter_key_setup_error(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with TestClient(create_app(tmp_path / "sessions.sqlite3")) as client:
        session = client.post("/sessions", json={
            "case_id": "case_01_b_demo",
            "case_version": sessions_api.CASE_B_DEMO_VERSION,
            "mode": "B",
        }).json()

        response = client.post(f"/sessions/{session['id']}/complete-ai")

    assert response.status_code == 503
    assert "OPENROUTER_API_KEY is missing" in response.json()["detail"]
    assert "restart the server" in response.json()["detail"]


def test_backend_env_example_has_a_valid_provider_model_pair(monkeypatch):
    monkeypatch.delenv("SOC_CONDITION_B_PROVIDER", raising=False)
    monkeypatch.delenv("SOC_CONDITION_B_MODEL", raising=False)
    example_env = Path(__file__).resolve().parents[1] / ".env.example"
    settings = Settings(_env_file=example_env)

    assert settings.condition_b_provider == "openrouter"
    assert settings.condition_b_model == "nvidia/nemotron-3-ultra-550b-a55b:free"


def test_settings_accept_gemini_for_condition_b(monkeypatch):
    monkeypatch.setenv("SOC_CONDITION_B_PROVIDER", "gemini")
    monkeypatch.setenv("SOC_CONDITION_B_MODEL", "gemini-3.5-flash-lite")

    settings = Settings(_env_file=None)

    assert settings.condition_b_provider == "gemini"
    assert settings.condition_b_model == "gemini-3.5-flash-lite"


def test_concurrent_ai_completion_runs_the_model_once(tmp_path, monkeypatch):
    report = {
        "scenario_id": "case_01",
        "scenario_version": "1.0",
        "condition": "B",
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "prompt_version": "condition-b-v4",
        "run_duration_ms": 1234,
        "summary": "Synthetic report summary.",
        "reported_iocs": [],
        "timeline": [],
        "recommended_actions": [],
    }
    model_started = Event()
    second_request_waiting = Event()
    release_model = Event()
    call_lock = Lock()
    request_lock = Lock()
    calls = 0
    lock_requests = 0

    def analyze(scenario, *, model, provider):
        nonlocal calls
        with call_lock:
            calls += 1
        model_started.set()
        assert release_model.wait(5)
        return SimpleNamespace(model_dump=lambda: report)

    monkeypatch.setattr("app.api.sessions.analyze_condition_b", analyze)
    original_condition_b_lock = sessions_api._condition_b_lock

    def tracked_condition_b_lock(session_id):
        nonlocal lock_requests
        lock = original_condition_b_lock(session_id)
        with request_lock:
            lock_requests += 1
            if lock_requests == 2:
                second_request_waiting.set()
        return lock

    monkeypatch.setattr(sessions_api, "_condition_b_lock", tracked_condition_b_lock)
    with TestClient(create_app(tmp_path / "sessions.sqlite3")) as client:
        session = client.post("/sessions", json={
            "case_id": "case_01", "case_version": "1.0", "mode": "B",
        }).json()
        url = f"/sessions/{session['id']}/complete-ai"
        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(client.post, url)
            assert model_started.wait(5)
            second = executor.submit(client.post, url)
            assert second_request_waiting.wait(5)
            release_model.set()
            responses = [first.result(timeout=10), second.result(timeout=10)]

    assert calls == 1
    assert [response.status_code for response in responses] == [200, 200]
    assert responses[0].json()["findings"] == report
    assert responses[1].json()["findings"] == report


def test_settings_reject_ollama_provider(monkeypatch):
    monkeypatch.setenv("SOC_CONDITION_B_PROVIDER", "ollama")

    with pytest.raises(ValueError):
        Settings(_env_file=None)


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


def test_case_endpoint_loads_pretty_printed_json_array(tmp_path):
    sessions_api.CASE_PATH.write_text(
        json.dumps([{"EventID": 4104, "SourceName": "PowerShell"}], indent=2),
        encoding="utf-8",
    )
    with TestClient(create_app(tmp_path / "sessions.sqlite3")) as client:
        response = client.get("/sessions/case-01")

    assert response.status_code == 200
    evidence = response.json()["evidence"]
    assert len(evidence) == 1
    assert json.loads(evidence[0]["text"]) == {
        "EventID": 4104,
        "SourceName": "PowerShell",
    }


def test_case_endpoint_reads_archive_when_standalone_json_is_missing(tmp_path, monkeypatch):
    evidence_path = tmp_path / "missing-evidence.json"
    archive_path = tmp_path / "case_01_data.7z"
    archive_path.touch()
    monkeypatch.setattr(sessions_api, "CASE_PATH", evidence_path)
    monkeypatch.setattr(sessions_api, "CASE_ARCHIVE_PATH", archive_path)
    expected_records = [{"EventID": 4104, "SourceName": "PowerShell"}]
    monkeypatch.setattr(
        sessions_api.subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args=args[0], returncode=0, stdout=json.dumps(expected_records).encode(), stderr=b""
        ),
    )

    with TestClient(create_app(tmp_path / "sessions.sqlite3")) as client:
        response = client.get("/sessions/case-01")

    assert response.status_code == 200
    assert len(response.json()["evidence"]) == 1
    assert json.loads(response.json()["evidence"][0]["text"]) == expected_records[0]


@pytest.mark.parametrize(
    ("case_id", "evidence_file", "payload", "expected_id"),
    [
        ("case_01", "case_01_evidence.json", [{"EventID": 1}], "EVENT-1"),
        ("case_02", "case_02_evidence.json", [{"EventID": 3}], "EVENT-1"),
        (
            "case_03",
            "case_03_evidence.json",
            {"metadata": {}, "events": [{"EvidenceID": "E001", "EventID": 4648}]},
            "E001",
        ),
    ],
)
def test_connected_case_routes_load_each_archive_and_validate_its_citations(
    tmp_path, monkeypatch, case_id, evidence_file, payload, expected_id
):
    evidence_path = tmp_path / f"missing-{evidence_file}"
    archive_path = tmp_path / f"{case_id}_data.7z"
    archive_path.touch()
    monkeypatch.setitem(
        sessions_api.CASE_CATALOG,
        case_id,
        {
            "title": f"Test {case_id}",
            "evidence_path": evidence_path,
            "archive_path": archive_path,
            "evidence_file": evidence_file,
        },
    )
    monkeypatch.setattr(
        sessions_api.subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args=args[0], returncode=0, stdout=json.dumps(payload).encode(), stderr=b""
        ),
    )

    with TestClient(create_app(tmp_path / f"{case_id}.sqlite3")) as client:
        case_response = client.get(f"/sessions/cases/{case_id}")
        assert case_response.status_code == 200
        assert case_response.json()["id"] == case_id
        assert case_response.json()["evidence"][0]["id"] == expected_id

        session = client.post("/sessions", json={
            "case_id": case_id,
            "case_version": "1.0",
            "mode": "A",
        }).json()
        url = f"/sessions/{session['id']}"
        valid = client.post(url + "/draft", json={"evidence_ids": [expected_id]})
        invalid = client.post(url + "/draft", json={"evidence_ids": ["not-in-this-case"]})

    assert valid.status_code == 200
    assert invalid.status_code == 422
