"""Schema and evidence validation for model generated session outputs."""
from app.schemas.scenario import AdviceClaim, LabelResult, ScenarioInput


def validate_advice(claims: list[AdviceClaim], scenario: ScenarioInput) -> list[AdviceClaim]:
    allowed = {record.id for record in scenario.evidence}
    unknown = {item for claim in claims for item in claim.evidence_ids} - allowed
    if unknown:
        raise ValueError("AI output references unknown evidence IDs: " + ", ".join(sorted(unknown)))
    if any(not claim.evidence_ids for claim in claims):
        raise ValueError("Every AI advice claim must cite evidence.")
    return claims


def validate_label(result: LabelResult, scenario: ScenarioInput) -> LabelResult:
    allowed = {record.id for record in scenario.evidence}
    unknown = set(result.supporting_evidence) - allowed
    if unknown:
        raise ValueError("AI output references unknown evidence IDs: " + ", ".join(sorted(unknown)))
    return result
