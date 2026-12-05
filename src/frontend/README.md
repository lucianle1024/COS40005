# COS40005 investigation frontend

## Start locally

Start the [FastAPI backend](../backend/README.md) on port 8000. Then run these commands from the repository root using Node.js 24.22.1:

```powershell
cd src/frontend
npm ci --ignore-scripts
npm run dev
```

Open localhost. If the backend is on another port, set `VITE_API_BASE_URL` before starting Vite. The backend must allow the frontend origin through CORS.

## Case selection

- **Connected sessions** support Cases 1, 2, and 3. Human-only findings save to the backend; AI-only runs the configured model; Human + AI loads advice for the selected case. Condition B defaults to OpenRouter and sends case evidence to the configured cloud provider. Use only with team approval; configure `OPENROUTER_API_KEY` in the backend, never in the frontend. Inference may take a long time and depends on provider availability and rate limits. Review choices stay in the open workspace.
- For Case 1 Condition B, select **Run one-record Condition B smoke test** to check the connected session, model request, persisted report, and report display using only the first real evidence record. It is not a full-case investigation or research result; the regular Condition B option continues to use the full Case 1 dataset.
- **Local case archives** let you choose Case 1, 2, or 3 on the case selection page, then open the matching `case_0N_data.7z`. The default password is prefilled. The browser decrypts the archive in a Web Worker, extracts only that case's evidence JSON, and keeps evidence and drafts local; it does not send archive contents to FastAPI. This path is human-only and does not include server advice or AI output.
- **Phishing demo** opens the four-record fixture and supports all three demo modes. Its draft storage is browser-local.

## Connected findings

Opening a connected case automatically starts or resumes that case and condition's session. Refreshing the same tab resumes the attempt. On desktop, scroll the evidence list independently of the selected record, and use the pagination controls to reach more records.

Save draft stores partial findings in SQLite. Finalise findings requires written reasoning and a case citation, then saves and locks the report. A request failure or conflict leaves unsaved edits in the editor. If another tab has finalised the session, copy any unsaved text before reloading to see the server's version.

## Checks

Run `npm test` and `npm run build`. To run the connected browser check locally, use a separate backend database, start both servers, run `npx playwright install chromium`, then run `node scripts/check-connected.mjs` from the frontend folder. Set `SOC_TEST_FRONTEND` for a different frontend URL. The script creates a test attempt and finalises it.
