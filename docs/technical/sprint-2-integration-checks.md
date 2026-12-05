# Sprint 2 integration verification | 5 December 2026

Nguyen Trong Tin · SCRUM-97–100, SCRUM-78 and SCRUM-61 · base 729fd3f

## Connected workbench

A clean browser context used 350 synthetic records and a disposable SQLite database. Human only resumed the same attempt, kept advice hidden, preserved edits on a failed save and detected a second tab submitting first. Human + AI recovered after a failed advice request. The test followed references, rejected, accepted and revised a suggestion, saved the draft and reloaded the revision. Final submission locked the report. SQLite recorded evidence views, advice exposures, review events and two analyst submissions per complete A/C run.

The AI-only check used a local HTTP fixture at the Ollama boundary. It verified the structured summary in the read-only workbench, server finalisation and mode locking. This verifies the application path only. It measures neither inference quality nor latency.

## Reproduction

Use the connected CI workflow for the synthetic browser run. It starts the fixture, sets OLLAMA_HOST and SOC_TEST_CONDITION_B=1, and runs node src/frontend/scripts/check-connected.mjs. Without that flag the script exercises A and C only. Use a fresh test database.

- Frontend directory — npm test (59 passed), npm run build and npm run format:check passed.
- Backend directory in Docker with the approved Case 1 archive and CASE_PATH set — python -m pytest -q -p no:cacheprovider (54 passed).
- Short /app container layout with the archive in tmpfs — python -m pytest -q tests/test_assessment.py tests/test_health.py tests/test_sessions.py (16 passed, a subset of the 54).

The original fixed-depth path lookup could raise IndexError at import under /app. The loader now checks CASE_PATH first. Review validation uses the claims cached for the current session. No inference is repeated when a user saves a review.

Scope excludes live model performance, Cases 2 and 3, scored participant trials and approval to recruit participants.
