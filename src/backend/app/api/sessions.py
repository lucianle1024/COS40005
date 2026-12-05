"""Open Case 1 sessions and persist draft or final findings."""
import json
import os
from pathlib import Path
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.ai.providers import case_advice, label_case
from app.db.repositories import Sessions
from app.domain.rules import InvalidTransition
from app.domain.types import Action, Mode
from app.schemas.scenario import AdviceClaim, ScenarioInput

# Fallback to case_01 if CASE_PATH is not set, for local development convenience.
CASE_ID = "case_01"
CASE_VERSION = "1.0"
CASE_PATH = Path(
    os.environ.get(
        "CASE_PATH",
        Path(__file__).resolve().parents[2] / "cases/case_01/case_01_evidence.json",            
    )
)

class OpenSession(BaseModel):
    case_id: str
    case_version: str
    mode: Mode
    attempt_key: UUID | None = None


class Findings(BaseModel):
    classification: Literal["undetermined", "benign", "suspicious", "malicious"] = "undetermined"
    reasoning: str = ""
    evidence_ids: list[str] = Field(default_factory=list)


def create_router(database_path: Path) -> APIRouter:
    router = APIRouter(prefix="/sessions", tags=["sessions"])
    store = Sessions(database_path)

    def load_case() -> ScenarioInput:
        contents = CASE_PATH.read_text(encoding="utf-8-sig")
        try:
            records = json.loads(contents)
        except json.JSONDecodeError:
            records = [
                json.loads(line) for line in contents.splitlines() if line.strip()
            ]
        if not isinstance(records, list):
            records = [records]
        return ScenarioInput(
            id=CASE_ID, version=CASE_VERSION, title="Endpoint Script Execution Alert",
            evidence=[
                {
                    "id": f"EVENT-{index}",
                    "type": "windows-event",
                    "text": json.dumps(record),
                }
                for index, record in enumerate(records, 1)
            ],
        )

    @router.get("/case-01")
    def get_case():
        return load_case()

    @router.post("", status_code=201)
    def open_case(request: OpenSession):
        if (request.case_id, request.case_version) != (CASE_ID, CASE_VERSION):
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
        valid_ids = {record.id for record in load_case().evidence}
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

    @router.get("/{session_id}/advice", response_model=list[AdviceClaim])
    def get_advice(session_id: str):
        session = get_session(session_id)
        if session["mode"] != Mode.COMBINED.value:
            raise HTTPException(403, "Advice is only available in Human + AI sessions.")
        return case_advice(load_case())

    @router.post("/{session_id}/complete-ai")
    def complete_ai(session_id: str):
<<<<<<< Updated upstream
        session = get_session(session_id)
        if session["mode"] != Mode.AI.value or session["status"] != "active":
            raise HTTPException(409, "Only active AI-only sessions can complete automatically.")
        return apply(session_id, Action.COMPLETE_AI, label_case(load_case()).model_dump())
=======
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
            if session["mode"] != Mode.AI.value or session["status"] != "active":
                raise HTTPException(409, "Only active AI-only sessions can complete automatically.")
            try:
                result = analyze_condition_b(load_case(), model=condition_b_model)
            except RuntimeError as error:
                raise HTTPException(503, f"Condition B model unavailable: {error}") from error
            except ValueError as error:
                raise HTTPException(502, f"Condition B returned an invalid report: {error}") from error
            return apply(session_id, Action.COMPLETE_AI, result.model_dump())
        finally:
            condition_b_lock.release()
>>>>>>> Stashed changes

    return router
