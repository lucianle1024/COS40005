"""Open case sessions and persist draft or final findings."""
import json
import os
import subprocess
from pathlib import Path
from threading import Lock
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.ai.condition_b_eval import OLLAMA_MODELS, analyze_condition_b
from app.ai.router import get_advice as generate_advice
from app.db.repositories import Sessions
from app.domain.rules import InvalidTransition
from app.domain.types import Action, Mode
from app.schemas.scenario import AdviceClaim, ScenarioInput

REPO_ROOT = Path(__file__).resolve().parents[4]
CASE_ID = "case_01"
CASE_VERSION = "1.0"
CASE_PATH = Path(
    os.environ.get(
        "CASE_PATH",
        REPO_ROOT / "data/scenarios/case_01/case_01_evidence.json",
    )
)
CASE_ARCHIVE_PATH = CASE_PATH.parent / "case_01_data.7z"
CASE_ARCHIVE_PASSWORD = os.environ.get("CASE_ARCHIVE_PASSWORD", "infected")
CASE_CATALOG = {
    "case_01": {
        "title": "Endpoint Script Execution Alert",
        "evidence_path": CASE_PATH,
        "archive_path": CASE_ARCHIVE_PATH,
        "evidence_file": "case_01_evidence.json",
    },
    "case_02": {
        "title": "Suspicious Active Directory Activity",
        "evidence_path": REPO_ROOT / "data/scenarios/case_02/case_02_evidence.json",
        "archive_path": REPO_ROOT / "data/scenarios/case_02/case_02_data.7z",
        "evidence_file": "case_02_evidence.json",
    },
    "case_03": {
        "title": "Endpoint Configuration Activity Review",
        "evidence_path": REPO_ROOT / "data/scenarios/case_03/case_03_evidence.json",
        "archive_path": REPO_ROOT / "data/scenarios/case_03/case_03_data.7z",
        "evidence_file": "case_03_evidence.json",
    },
}
_condition_b_locks = {}
_condition_b_locks_guard = Lock()


def _condition_b_lock(session_id: str):
    with _condition_b_locks_guard:
        return _condition_b_locks.setdefault(session_id, Lock())

class OpenSession(BaseModel):
    case_id: str
    case_version: str
    mode: Mode
    attempt_key: UUID | None = None


class Findings(BaseModel):
    classification: Literal["undetermined", "benign", "suspicious", "malicious"] = "undetermined"
    reasoning: str = ""
    evidence_ids: list[str] = Field(default_factory=list)


def create_router(database_path: Path, *, condition_b_model: str) -> APIRouter:
    if condition_b_model not in OLLAMA_MODELS:
        raise ValueError(
            "SOC_CONDITION_B_MODEL must be one of the configured local Ollama models."
        )
    router = APIRouter(prefix="/sessions", tags=["sessions"])
    store = Sessions(database_path)

    def load_case(case_id: str) -> ScenarioInput:
        case_info = CASE_CATALOG.get(case_id)
        if case_info is None:
            raise HTTPException(404, "Case not found.")
        evidence_path = CASE_PATH if case_id == "case_01" else case_info["evidence_path"]
        archive_path = CASE_ARCHIVE_PATH if case_id == "case_01" else case_info["archive_path"]
        try:
            if evidence_path.is_file():
                contents = evidence_path.read_text(encoding="utf-8-sig")
            elif archive_path.is_file():
                result = subprocess.run(
                    [
                        "7z",
                        "x",
                        "-so",
                        f"-p{CASE_ARCHIVE_PASSWORD}",
                        str(archive_path),
                        case_info["evidence_file"],
                    ],
                    check=True,
                    capture_output=True,
                    timeout=60,
                )
                contents = result.stdout.decode("utf-8-sig")
            else:
                raise FileNotFoundError(f"{case_id} evidence JSON and archive are both missing.")
        except (OSError, subprocess.SubprocessError, UnicodeDecodeError) as error:
            raise HTTPException(
                503,
                f"{case_id} evidence is unavailable. Check the evidence archive, password, and 7-Zip installation.",
            ) from error
        try:
            records = json.loads(contents)
        except json.JSONDecodeError:
            records = [
                json.loads(line) for line in contents.splitlines() if line.strip()
            ]
        if isinstance(records, dict) and isinstance(records.get("events"), list):
            records = records["events"]
        if not isinstance(records, list) or not all(isinstance(record, dict) for record in records):
            raise HTTPException(503, f"{case_id} evidence must contain a JSON event array.")
        return ScenarioInput(
            id=case_id, version=CASE_VERSION, title=case_info["title"],
            evidence=[
                {
                    "id": str(record.get("EvidenceID") or f"EVENT-{index}"),
                    "type": "windows-event",
                    "text": json.dumps(record),
                }
                for index, record in enumerate(records, 1)
            ],
        )

    @router.get("/case-01")
    def get_case_one():
        return load_case("case_01")

    @router.get("/cases/{case_id}")
    def get_case(case_id: str):
        return load_case(case_id)

    @router.post("", status_code=201)
    def open_case(request: OpenSession):
        if request.case_id not in CASE_CATALOG or request.case_version != CASE_VERSION:
            raise HTTPException(404, "Case version not found.")
        return store.open(request.case_id, request.case_version, request.mode, request.attempt_key)

    @router.get("/{session_id}")
    def get_session(session_id: str):
        try:
            return store.get(session_id)
        except KeyError:
            raise HTTPException(404, "Session not found.") from None

    def apply(session_id: str, action: Action, findings: dict):
        try:
            return store.apply(session_id, action, findings)
        except KeyError:
            raise HTTPException(404, "Session not found.") from None
        except InvalidTransition as error:
            raise HTTPException(409, str(error)) from error

    def save_findings(session_id: str, findings: Findings, action: Action):
        session = get_session(session_id)
        valid_ids = {record.id for record in load_case(session["case_id"]).evidence}
        if set(findings.evidence_ids) - valid_ids:
            raise HTTPException(422, "A citation does not exist in this case version.")
        if action is Action.FINALISE and (not findings.reasoning.strip() or not findings.evidence_ids):
            raise HTTPException(422, "Final findings require reasoning and at least one citation.")
        return apply(session_id, action, findings.model_dump())

    @router.post("/{session_id}/draft")
    def save_draft(session_id: str, findings: Findings):
        return save_findings(session_id, findings, Action.SAVE)

    @router.post("/{session_id}/finalise")
    def finalise(session_id: str, findings: Findings):
        return save_findings(session_id, findings, Action.FINALISE)

    @router.get("/{session_id}/advice")
    def get_advice(session_id: str):
        session = get_session(session_id)
        if session["mode"] != Mode.COMBINED.value:
            raise HTTPException(403, "Advice is only available in Human + AI sessions.")
        if session.get("ai_advice") is not None:
            return {"claims": session["ai_advice"], "metadata": session["ai_metadata"]}
        try:
            claims, metadata = generate_advice(load_case(session["case_id"]))
            cached = store.cache_advice(session_id, [claim.model_dump() for claim in claims], metadata)
            return {"claims": cached["ai_advice"], "metadata": cached["ai_metadata"]}
        except Exception as error:
            raise HTTPException(502, f"AI advice generation failed: {error}") from error

    @router.post("/{session_id}/complete-ai")
    def complete_ai(session_id: str):
        condition_b_lock = _condition_b_lock(session_id)
        acquired = condition_b_lock.acquire(blocking=False)
        if not acquired:
            with condition_b_lock:
                session = get_session(session_id)
                if session["status"] == "finalised":
                    return session
                raise HTTPException(
                    409,
                    "Condition B completion is already in progress for this session.",
                )
        try:
            session = get_session(session_id)
            if session["status"] == "finalised":
                return session

            if session["mode"] != Mode.AI.value or session["status"] != "active":
                raise HTTPException(409, "Only active AI-only sessions can complete automatically.")
            try:
                result = analyze_condition_b(load_case(session["case_id"]), model=condition_b_model)
            except RuntimeError as error:
                raise HTTPException(503, f"Condition B model unavailable: {error}") from error
            except ValueError as error:
                raise HTTPException(502, f"Condition B returned an invalid report: {error}") from error
            return apply(session_id, Action.COMPLETE_AI, result.model_dump())
        finally:
            condition_b_lock.release()

    return router
