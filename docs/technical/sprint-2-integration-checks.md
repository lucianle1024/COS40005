# Sprint 2 integration checks | 6 December 2026

SCRUM-78 and SCRUM-61 • Integration branch with main at 399a115

## Connected investigation

The browser opened Case 1 through React and FastAPI with 350 synthetic records and a disposable SQLite database. The Human only check resumed a session, kept advice hidden, recovered from a stalled save and protected local edits after another tab submitted. Human + AI retried an advice request, traced citations, reviewed suggestions, saved a revision and restored it on reload. The browser verified finalisation and read-only state. The API accepted interaction events.

The AI-only check used a synthetic report at the provider boundary. It verified server completion, read-only output and mode locking after reload. The separate live OpenRouter smoke test requires a configured key. This run makes no claim about live inference or participant outcomes.

## Results and reproduction

- Frontend — 69 tests passed. npm run build and npm run format:check passed.
- Backend — 71 tests and four subtests passed in Docker with the approved case_01_evidence.json extracted by name into temporary memory. Run python -m pytest -q -p no:cacheprovider from src/backend.
- Browser — follow .github/workflows/connected-ci.yml with a fresh database and SOC_TEST_CONDITION_B=fixture. The test-only ASGI entry point is tests/browser_fixture.py. Production still uses app.main:app.
- No critical defect was observed in these journeys. Full live-provider trials, participant testing and PR approval remain separate.
