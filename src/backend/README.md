# COS40005 FastAPI backend

The backend includes a deterministic fixed-rule `POST /investigate` prototype,
session routes for Conditions A/B/C, and a configurable AI provider for
Condition B. The connected app defaults to OpenRouter; the standalone
evaluation CLI also supports OpenRouter and Gemini. Research scoring and
participant study contracts remain under review.

## Python environment

The backend dependency set is tested with Python 3.13.

### PowerShell

From the repository root:

```powershell
cd src/backend
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]" -c constraints.txt
```

### Bash

From the repository root:

```bash
cd src/backend
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]" -c constraints.txt
```

This is a local development build. Case 1 Human + AI serves fixed-rule claims from `GET /sessions/{session_id}/advice`. The route is limited to Human + AI sessions. Individual review decisions are held in the React workspace. Participant access control and telemetry API integration remain outside this increment.

From `src/backend`, start the FastAPI development server:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

With the virtual environment activated, the same command works in Bash. Leave the server running. Open the interactive Swagger API page at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

The default CORS settings allow the frontend on ports 5173, 5174, and 5175. If you use another port, set `SOC_ALLOWED_ORIGINS` to a JSON list of allowed origins.

Connected sessions support Cases 1, 2, and 3. `GET /sessions/cases/{case_id}` reads the matching evidence JSON when present; otherwise it extracts only the evidence member from that case's `case_0N_data.7z` using the local 7-Zip executable. The API checks `PATH` and standard Windows installation folders; set `CASE_7Z_PATH` if 7-Zip is installed elsewhere. The archive password defaults to `infected`; set `CASE_ARCHIVE_PASSWORD` to override it. Case 1 also retains the legacy `GET /sessions/case-01` route. One-record Condition B smoke tests are available for Cases 1 and 2 as `case_01_b_demo` and `case_02_b_demo`; they verify the connected provider path without analyzing the full datasets. A separate extracted JSON file is not required.

## Case evidence and connected sessions

In Swagger, expand **POST /investigate**, click **Try it out**, enter a JSON request, and click **Execute**. Session routes load `data/scenarios/case_01/case_01_evidence.json` from the repository root by default; set `CASE_PATH` to an available evidence file if it is elsewhere. The request body wraps evidence records in the case fields, for example:

```json
{
  "id": "case_01",
  "version": "1.0",
  "title": "Endpoint Script Execution Alert",
  "evidence": [
    { "id": "EVENT-1", "type": "windows-event", "text": "{\"EventID\": 4104}" }
  ]
}
```

`POST /investigate` is a deterministic fixed-rule prototype, not the LLM Condition B baseline. Connected sessions support all three repository cases. Condition B runs the configured AI provider through `POST /sessions/{session_id}/complete-ai`; the default OpenRouter provider sends evidence to OpenRouter in bounded sequential batches. Gemini requests have a 15-second minimum interval to reduce free-tier input-token-per-minute errors, so full-case runs can take longer. This pacing cannot prevent limits caused by other traffic sharing the Google project. Condition C uses the configured advice provider. Case 3's researcher-only truth and experimental advice files are never loaded by these session routes.

## Session conditions

- **Condition A:** human-only.
- **Condition B:** AI-only.
- **Condition C:** human plus AI.

The session API provides these behaviors:

- `GET /sessions/cases/{case_id}` serves case metadata and evidence records, excluding evaluation answer keys. Supported IDs are `case_01`, `case_02`, and `case_03`.
- `GET /sessions/case-01-b-demo` serves a separately identified, one-record Case 1 smoke-test scenario. It can only be opened in AI-only mode and must not be used as a full investigation or research result.
- `POST /sessions` opens an attempt and records its start time. Repeating the same attempt key, case version, and mode resumes that attempt.
- `GET /sessions/{id}` returns saved state. Draft and finalise routes save human findings. Finalisation requires reasoning and a case citation; subsequent writes return a conflict.
- `POST /sessions/{id}/complete-ai` runs the configured Condition B provider for an active AI-only session and saves its structured report. `POST /investigate` remains a separate fixed-rule prototype.
- In Condition C, `GET /sessions/{session_id}/advice` serves advice for that session's selected case. This route is limited to Human + AI sessions. Individual review decisions are held in the React workspace.

This is a local development build. Participant access control and telemetry are outside this increment. Automated tests prove code-level support for the behaviors they exercise, but do not measure participant performance or establish research outcomes. Participant testing requires session records and telemetry so that participant actions and investigation outcomes can be analyzed using the evaluation metrics.

`SOC_SESSION_DATABASE` overrides the default `investigation-sessions.sqlite3` in the backend working directory. The connected app defaults to `SOC_CONDITION_B_PROVIDER=openrouter` and `SOC_CONDITION_B_MODEL=nvidia/nemotron-3-ultra-550b-a55b:free`. OpenRouter and Gemini are the supported cloud providers; the OpenRouter pair is the default in `.env.example`, with Gemini documented there as an alternative. OpenRouter free-model availability and rate limits can change, and a provider failure may require restarting the analysis. Condition B evidence is sent to the configured provider; obtain team approval before using real case data with a cloud provider. Use the one-record Case 1 B smoke test to check the connected flow; it does not replace full-case analysis. Tests that need a database use a temporary SQLite database; use a separate database for any manual testing.

### OpenRouter key setup and ownership

The backend reads `OPENROUTER_API_KEY` from the backend process environment. If OpenRouter is selected and the key is missing, Condition B returns a setup error; set the key and restart the backend before retrying. Do not put the key in `.env`, `.env.example`, source code, frontend variables, or browser assets.

To use Gemini in the connected app, set `SOC_CONDITION_B_PROVIDER=gemini` and `SOC_CONDITION_B_MODEL=gemini-3.5-flash-lite` in the backend `.env` file, then provide `GEMINI_API_KEY` in the backend process environment. The backend also accepts `GOOGLE_API_KEY`. Install the backend's `evaluation` extra if the Google GenAI SDK is not already installed.

From `src/backend`, securely enter a local key in PowerShell and start the backend in the same terminal:

```powershell
$secureKey = Read-Host "OpenRouter API key" -AsSecureString
$env:OPENROUTER_API_KEY = [System.Net.NetworkCredential]::new("", $secureKey).Password
Remove-Variable secureKey
try {
    .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
} finally {
    Remove-Item Env:OPENROUTER_API_KEY -ErrorAction SilentlyContinue
}
```

In Bash, use a hidden prompt and start the backend from that shell:

```bash
read -r -s -p "OpenRouter API key: " OPENROUTER_API_KEY
printf '\n'
export OPENROUTER_API_KEY
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
unset OPENROUTER_API_KEY
```

For shared CI, use a **project-managed OpenRouter key**, not a teammate's personal key. Add it as the repository Actions secret `OPENROUTER_API_KEY` under **Settings → Secrets and variables → Actions**. The connected workflow uses that secret only for its backend process and runs the live Condition B smoke test only on manual dispatch when the secret is available; ordinary push/PR CI remains mocked/offline, and forked PRs do not receive secrets. Keep the key out of frontend configuration and test logs.

The project lead should designate a named key steward before enabling the shared secret. Record the steward, secret scope, approved usage budget, and last rotation date in the team's private credential inventory (not in this repository). Restrict GitHub secret access to maintainers who need it, set a hard OpenRouter usage limit/budget, disable automatic top-ups unless explicitly approved, and rotate the key on the team's schedule and after exposure or a steward/access change. Individual developers may use their own keys locally.

## Run backend tests

Run the commands below from `src/backend`. With the virtual environment activated, use `python`. In PowerShell without activation, use `.\.venv\Scripts\python.exe` instead of `python`.

### Focused health and assessment checks

```bash
python -m pytest -q tests/test_health.py tests/test_assessment.py
```

### Run the test suite in Docker

Build from this directory so the Dockerfile can copy the backend files, then run
the container without mounting the repository:

```bash
docker build -t cos40005-backend .
docker run --rm cos40005-backend
```

The image includes `app/` and `tests/`; its default command runs the full test
suite.

The tests cover liveness, OpenAPI registration, offline Condition B output
validation with a stubbed model response, and session persistence of the
structured report. They do not prove analytical accuracy. Dependencies are
declared as compatible ranges; lock resolved versions once the team has
verified installation.

The standalone Condition B CLI uses the same analysis module as the session
API. It is optional and is not used by the fixed-rule `/investigate` endpoint.
To install the CLI's provider dependencies, include the `evaluation` extra:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev,evaluation]"
```

From `src/backend`, run it with a JSON file matching the shared
`ScenarioInput` schema:

```powershell
.\.venv\Scripts\python.exe -m app.ai.condition_b_eval input-scenario.json output-report.json
```

Add `--model <model-id>` to select a model for a one-off run. Run the module
without arguments to use the interactive slash-command interface:

```powershell
.\.venv\Scripts\python.exe -m app.ai.condition_b_eval
```

In interactive mode, enter `/model` to choose OpenRouter's default model or
one of the listed OpenRouter free model IDs, or Gemini
`gemini-3.5-flash-lite`; `/run` provides the scenario and output JSON paths,
`/help` lists commands, and `/quit` exits. The selection lasts for that
interactive session. OpenRouter requires `OPENROUTER_API_KEY`; Gemini requires
`GEMINI_API_KEY` or `GOOGLE_API_KEY`. Free OpenRouter models may still have no
endpoint compatible with the backend's no-data-collection policy. The
connected app's model is configured server-side with `SOC_CONDITION_B_MODEL`;
the standalone CLI has an interactive model picker.

The current prompt/schema is `condition-b-v4` and accepts `ip`, `domain`,
`md5`, `sha1`, and `sha256` IOC types. The connected app batches large evidence
sets at 100,000 serialized characters per batch. A model selection is fixed
server-side for Mode B to keep runs comparable; participants cannot choose a
model.
`run_duration_ms` measures from immediately before the provider request
through structured-response and evidence-reference validation; it excludes
process startup, input loading, and client construction. The team must approve
the case, scoring, prompt, and timing contracts before using outputs as study
results.

The frontend does not send the draft telemetry events yet. Telemetry capture remains **storage-only**; SCRUM-102 API/UI integration is pending. The structured Condition B result is stored in `investigation_sessions.findings`. Do not use draft telemetry timestamps as final study outcomes.

To run the focused telemetry storage and contract tests:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_telemetry.py tests/test_telemetry_contract.py
```

- app/main.py: construct FastAPI and register implemented routes.
- app/config.py: environment settings, model selection, and allowed frontend origins.
- app/api/: health, fixed-rule investigations, and session lifecycle endpoints.
- app/schemas/: validated scenario, session, event, report, and AI contracts.
- app/domain/: session lifecycle transitions and investigation rules.
- app/services/: future workflow coordination.
- app/ai/: fixed-rule prototype and Condition B model analysis shared by the API and CLI.
- app/db/: SQLite repositories and telemetry storage.
- tests/: backend behaviour and API checks.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The telemetry tests use `tmp_path` and never read or overwrite the local `investigation-sessions.sqlite3` file. The production database file is excluded by `.gitignore`.

To initialise an empty local database (not tracked in Git), from `src/backend`:

```powershell
.\.venv\Scripts\python.exe -c "from pathlib import Path; from app.db.telemetry import TelemetryStore; TelemetryStore(Path('cos40005-study.sqlite3')); print('SQLite ready')"
```

This creates the four tables locally. Re-running it is safe; teammates create their own local database after pulling.
