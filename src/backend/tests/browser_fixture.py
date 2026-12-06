"""Synthetic provider for isolated browser checks. Never imported by the application."""
from types import SimpleNamespace

from app.api import sessions
from app.main import create_app


def synthetic_report(scenario, *, model, provider):
    return SimpleNamespace(model_dump=lambda: {
        "case_id": scenario.id,
        "condition": "B",
        "model": model,
        "prompt_version": "test-only",
        "run_duration_ms": 1,
        "summary": "Synthetic browser test report.",
        "reported_iocs": [],
        "timeline": [],
        "recommended_actions": [],
    })


sessions.analyze_condition_b = synthetic_report
app = create_app()
