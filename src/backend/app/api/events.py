"""Accept Case 1 evidence opens and visible advice using the telemetry contract."""

from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.ai.providers import case_advice
from app.api.sessions import CASE_ID, CASE_VERSION, load_case
from app.db.repositories import Sessions
from app.db.telemetry import TelemetryStore


class EvidenceMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_id: str


class EventEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str
    session_id: str
    occurred_at_utc: str
    elapsed_ms: int = Field(strict=True, ge=0)
    ui_target: str | None


class EvidenceView(EventEnvelope):
    event_type: Literal["evidence_view"]
    metadata: EvidenceMetadata


class SuggestionMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    suggestion_id: str


class SuggestionShown(EventEnvelope):
    event_type: Literal["ai_suggestion_shown"]
    metadata: SuggestionMetadata


ClientEvent = Annotated[EvidenceView | SuggestionShown, Field(discriminator="event_type")]


def create_router(database_path: Path) -> APIRouter:
    router = APIRouter(prefix="/events", tags=["events"])
    sessions = Sessions(database_path)

    @router.post("", response_model=ClientEvent)
    def record_event(event: ClientEvent):
        try:
            session = sessions.get(event.session_id)
        except KeyError:
            raise HTTPException(404, "Session not found.") from None
        if (session["case_id"], session["case_version"]) != (CASE_ID, CASE_VERSION):
            raise HTTPException(422, "This case version does not support evidence recording.")
        case = load_case()
        if isinstance(event, EvidenceView):
            if not any(record.id == event.metadata.evidence_id for record in case.evidence):
                raise HTTPException(422, "Evidence does not exist in this case version.")
        elif not any(claim.id == event.metadata.suggestion_id for claim in case_advice(case)):
            raise HTTPException(422, "Advice does not exist in this case version.")
        try:
            return TelemetryStore(database_path).record_event(event.model_dump())
        except ValueError as error:
            raise HTTPException(422, str(error)) from error

    return router
