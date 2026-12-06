import { StrictMode, useCallback, useState } from 'react';
import type { FormEvent } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
import { loadLocalCaseArchive, LOCAL_CASES } from './api/case-archive';
import type { LocalCaseId } from './api/case-archive';
import type { InvestigationCase } from './api/generated';
import { activeCaseSessionKey, openConnectedCase } from './api/sessions';
import './styles.css';
const params = new URLSearchParams(window.location.search);
const modeParam = params.get('mode');
const mode = modeParam === 'B' || modeParam === 'C' ? modeParam : 'A';
const selectedCase = params.get('case');
const connectedDemoCaseId =
  selectedCase === 'case_01_b_demo' || selectedCase === 'case_02_b_demo' ? selectedCase : undefined;
const connectedCaseId =
  connectedDemoCaseId ??
  (selectedCase && Object.hasOwn(LOCAL_CASES, selectedCase)
    ? (selectedCase as LocalCaseId)
    : undefined);
const loadConnectedCase = connectedCaseId
  ? () => openConnectedCase(connectedCaseId, mode, params.get('session'))
  : undefined;

function CaseSelection() {
  const activeId = sessionStorage.getItem(activeCaseSessionKey);
  const [localCase, setLocalCase] = useState<InvestigationCase | null>(null);
  const [selectedLocalCaseId, setSelectedLocalCaseId] = useState<LocalCaseId>('case_01');
  const [source, setSource] = useState<'local' | 'connected'>('local');
  const [condition, setCondition] = useState<'A' | 'B' | 'C'>('A');
  const [useConditionBDemo, setUseConditionBDemo] = useState(false);
  const [archiveFile, setArchiveFile] = useState<File | null>(null);
  const [password, setPassword] = useState('infected');
  const [loadingArchive, setLoadingArchive] = useState(false);
  const [archiveError, setArchiveError] = useState('');
  const loadLocalCase = useCallback(async () => {
    if (!localCase) throw new Error('No local archive has been loaded.');
    return localCase;
  }, [localCase]);

  async function submitInvestigation(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (source === 'connected') {
      const caseId =
        useConditionBDemo &&
        (selectedLocalCaseId === 'case_01' || selectedLocalCaseId === 'case_02') &&
        condition === 'B'
          ? `${selectedLocalCaseId}_b_demo`
          : selectedLocalCaseId;
      window.location.assign(`?case=${caseId}&mode=${condition}`);
      return;
    }
    if (!archiveFile) return;
    setLoadingArchive(true);
    setArchiveError('');
    try {
      setLocalCase(await loadLocalCaseArchive(selectedLocalCaseId, archiveFile, password));
      setArchiveFile(null);
    } catch (error) {
      setArchiveError(error instanceof Error ? error.message : 'Could not open this archive.');
    } finally {
      setLoadingArchive(false);
    }
  }

  if (localCase) return <App loadCase={loadLocalCase} initialMode={condition} />;

  return (
    <main className="case-selection">
      <p className="case-selection-unit">COS40005</p>
      <h1>Choose an investigation</h1>
      {activeId && (
        <a href={'?case=case_01&session=' + encodeURIComponent(activeId)}>Resume investigation</a>
      )}
      <section className="panel case-option" aria-labelledby="investigation-title">
        <h2 id="investigation-title">Investigation setup</h2>
        <form className="local-archive-form" onSubmit={submitInvestigation}>
          <label>
            Dataset
            <select
              value={selectedLocalCaseId}
              onChange={(event) => {
                setSelectedLocalCaseId(event.currentTarget.value as LocalCaseId);
                setArchiveFile(null);
                setArchiveError('');
              }}
            >
              {(Object.keys(LOCAL_CASES) as LocalCaseId[]).map((caseId) => (
                <option key={caseId} value={caseId}>
                  {caseId.replace('_', ' ')} — {LOCAL_CASES[caseId].title}
                </option>
              ))}
            </select>
          </label>
          <label>
            Evidence source
            <select
              value={source}
              onChange={(event) => {
                const nextSource = event.currentTarget.value as 'local' | 'connected';
                setSource(nextSource);
                setArchiveError('');
                if (nextSource === 'local' && condition === 'B') setCondition('A');
              }}
            >
              <option value="local">Local encrypted archive</option>
              <option value="connected">Connected session</option>
            </select>
          </label>
          <label>
            Condition
            <select
              value={condition}
              onChange={(event) => setCondition(event.currentTarget.value as 'A' | 'B' | 'C')}
            >
              <option value="A">A — Human only</option>
              <option value="B" disabled={source === 'local'}>
                B — AI only{source === 'local' ? ' (connected only)' : ''}
              </option>
              <option value="C">C — Human + AI</option>
            </select>
          </label>
          {source === 'local' && (
            <>
              <label>
                {selectedLocalCaseId.replace('_', ' ')} archive (.7z)
                <input
                  type="file"
                  key={selectedLocalCaseId}
                  accept=".7z,application/x-7z-compressed"
                  required
                  onChange={(event) => setArchiveFile(event.currentTarget.files?.[0] ?? null)}
                />
              </label>
              <label>
                Archive password
                <input
                  type="password"
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(event) => setPassword(event.currentTarget.value)}
                />
              </label>
            </>
          )}
          {source === 'connected' &&
            condition === 'B' &&
            (selectedLocalCaseId === 'case_01' || selectedLocalCaseId === 'case_02') && (
              <label>
                <input
                  type="checkbox"
                  checked={useConditionBDemo}
                  onChange={(event) => setUseConditionBDemo(event.currentTarget.checked)}
                />
                {selectedLocalCaseId === 'case_01'
                  ? 'Run one-record Condition B smoke test'
                  : 'Run one-record Case 2 Condition B smoke test'}
              </label>
            )}
          <button
            type="submit"
            className="primary-button"
            disabled={(source === 'local' && !archiveFile) || loadingArchive}
          >
            {loadingArchive
              ? 'Reading archive…'
              : source === 'local'
                ? 'Open local investigation'
                : 'Open connected session'}
          </button>
          {archiveError && (
            <p className="local-archive-error" role="alert">
              {archiveError}
            </p>
          )}
          <p className="local-archive-note" role="status">
            {source === 'local'
              ? 'The selected archive is decrypted in this browser and is not uploaded.'
              : 'Connected sessions require the FastAPI backend to be running.'}
          </p>
          {source === 'connected' && condition === 'B' && (
            <p className="local-archive-note" role="note">
              Condition B sends evidence to the configured AI provider. The default provider is
              OpenRouter; use only with your team’s approval.
            </p>
          )}
        </form>
      </section>
      <section className="panel case-option" aria-labelledby="demo-title">
        <h2 id="demo-title">Phishing demo</h2>
        <p>Try the workbench with four synthetic records and browser-local findings.</p>
        <a className="secondary-button" href="?case=demo">
          Open phishing demo
        </a>
      </section>
    </main>
  );
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    {selectedCase === 'demo' || loadConnectedCase ? (
      <App
        loadConnectedCase={loadConnectedCase}
        connectedCaseId={connectedCaseId}
        initialMode={mode}
      />
    ) : (
      <CaseSelection />
    )}
  </StrictMode>,
);
