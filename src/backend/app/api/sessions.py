"""Open Case 1 sessions and persist draft or final findings."""
import json
import os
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

# Fallback to case_01 if CASE_PATH is not set, for local development convenience.
CASE_ID = "case_01"
CASE_VERSION = "1.0"


def _case_path() -> Path:
    configured = os.environ.get("CASE_PATH")
    if configured:
        return Path(configured)
    relative = Path("data/scenarios/case_01/case_01_evidence.json")
    return next(
        (root / relative for root in Path(__file__).resolve().parents if (root / relative).is_file()),
        Path(__file__).resolve().parents[2] / "cases/case_01/case_01_evidence.json",
    )


CASE_PATH = _case_path()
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


class AnalystReview(BaseModel):
    decision: Literal["accept", "revise", "reject"]
    revision: str = ""


class Findings(BaseModel):
    classification: Literal["undetermined", "benign", "suspicious", "malicious"] = "undetermined"
    reasoning: str = ""
    evidence_ids: list[str] = Field(default_factory=list)
    reviews: dict[str, AnalystReview] | None = None


def load_case() -> ScenarioInput:
    content = CASE_PATH.read_text(encoding="utf-8-sig")
    records = (
        (json.dumps(event) for event in json.loads(content))
        if content.lstrip().startswith("[")
        else content.splitlines()
    )
    return ScenarioInput(
        id=CASE_ID, version=CASE_VERSION, title="Endpoint Script Execution Alert",
        evidence=[
            {"id": f"EVENT-{index}", "type": "windows-event", "text": line}
            for index, line in enumerate(records, 1)
            if line.strip()
        ],
    )


def create_router(database_path: Path, *, condition_b_model: str) -> APIRouter:
    if condition_b_model not in OLLAMA_MODELS:
        raise ValueError(
            "SOC_CONDITION_B_MODEL must be one of the configured local Ollama models."
        )
    router = APIRouter(prefix="/sessions", tags=["sessions"])
    store = Sessions(database_path)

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
        scenario = load_case()
        valid_ids = {record.id for record in scenario.evidence}
        if findings.reviews:
            session = get_session(session_id)
            if session["mode"] != Mode.COMBINED.value:
                raise HTTPException(403, "Reviews require a Human + AI session.")
            if set(findings.reviews) - {claim["id"] for claim in session["ai_advice"] or []}:
                raise HTTPException(422, "Unknown advice claim for this case.")
        if set(findings.evidence_ids) - valid_ids:
            raise HTTPException(422, "A citation does not exist in this case version.")
        if action is Action.FINALISE and (not findings.reasoning.strip() or not findings.evidence_ids):
            raise HTTPException(422, "Final findings require reasoning and at least one citation.")
        return apply(session_id, action, findings.model_dump(exclude_none=True))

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
            claims, metadata = generate_advice(load_case())
            cached = store.cache_advice(session_id, [claim.model_dump() for claim in claims], metadata)
            return {"claims": cached["ai_advice"], "metadata": cached["ai_metadata"]}
        except Exception as error:
            raise HTTPException(502, f"AI advice generation failed: {error}") from error

    @router.post("/{session_id}/complete-ai")
    def complete_ai(session_id: str):
        session = get_session(session_id)
        if session["mode"] != Mode.AI.value or session["status"] != "active":
            raise HTTPException(409, "Only active AI-only sessions can complete automatically.")
        with _condition_b_lock(session_id):
            session = get_session(session_id)
            if session["status"] == "finalised":
                return session
            if session["mode"] != Mode.AI.value or session["status"] != "active":
                raise HTTPException(409, "Only active AI-only sessions can complete automatically.")
            try:
                result = analyze_condition_b(load_case(), model=condition_b_model)
            except RuntimeError as error:
                raise HTTPException(503, f"Condition B model unavailable: {error}") from error
            except ValueError as error:
                raise HTTPException(502, f"Condition B returned an invalid report: {error}") from error
            return apply(session_id, Action.COMPLETE_AI, result.model_dump())

    return router
