"""Record explicit reviews of previously displayed Case 1 advice."""

from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException

from app.api.events import EventEnvelope
from app.db.telemetry import TelemetryStore


class AdviceDecision(EventEnvelope):
    suggestion_id: str
    decision: Literal["accept", "modify", "reject"]


def create_router(database_path: Path) -> APIRouter:
    router = APIRouter(prefix="/decisions", tags=["decisions"])

    @router.post("", response_model=AdviceDecision)
    def record_decision(choice: AdviceDecision):
        try:
            TelemetryStore(database_path).record_event({
                **choice.model_dump(exclude={"suggestion_id", "decision"}),
                "event_type": "ai_suggestion_reviewed",
                "metadata": {"suggestion_id": choice.suggestion_id, "decision": choice.decision},
            })
        except ValueError as error:
            status = 404 if str(error) == "Unknown session_id" else 422
            raise HTTPException(status, str(error)) from error
        return choice

    return router
