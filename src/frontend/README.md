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

- **Case 1** opens the connected Windows-event workbench. Human only allows investigation and findings. AI only runs the server-configured local Ollama model and displays its saved structured report; inference may take several minutes. Human + AI loads the configured advice (fixed rules by default) with links to matching Case 1 records. SQLite stores analyst findings and records evidence opens, advice exposures, review choices and successful report submissions. Save draft stores review choices and revision text with the session. Add to findings also copies a reviewed claim into the report.
- **Phishing demo** opens the four-record fixture and supports all three demo modes. Its draft storage is browser-local.

## Connected findings

Students choose a mode to open Case 1 and see the evidence. The mode stays fixed until submission. AI only submits its assessment automatically. Refreshing the same tab resumes the attempt. On desktop, scroll the evidence list independently of the selected record, and use the pagination controls to reach more records.

Save draft stores partial findings in SQLite. Finalise findings requires written reasoning and a case citation, then saves and locks the report. A request failure or conflict leaves unsaved edits in the editor. If another tab has finalised the session, copy any unsaved text before reloading to see the server's version.

## Checks

Run `npm test` and `npm run build`. To run the connected browser check locally, use a separate backend database, start both servers, run `npx playwright install chromium`, then run `node scripts/check-connected.mjs` from the frontend folder. Set `SOC_TEST_FRONTEND` for a different frontend URL. The script creates a test attempt and finalises it.
