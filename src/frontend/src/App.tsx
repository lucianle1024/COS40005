import { validateFindings } from './state/investigation';
import { useCallback, useState } from 'react';
import type { ConnectedCaseLoader } from './api/sessions';
import { loadDemoCase } from './api/demo-provider';
import { useInvestigation } from './hooks/useInvestigation';
import type { CaseLoader } from './hooks/useInvestigation';
import { CaseHeader } from './components/CaseHeader';
import { EvidencePanel } from './components/EvidencePanel';
import { AdvicePanel } from './components/AdvicePanel';
import { FindingsPanel } from './components/FindingsPanel';
import { FindingsActions } from './components/FindingsActions';
import { AutomatedOutput } from './components/AutomatedOutput';
import { Modal } from './components/Modal';
import { Icon } from './components/Icons';
import { BackendConnection } from './components/BackendConnection';

export interface AppProps {
  loadCase?: CaseLoader;
  loadConnectedCase?: ConnectedCaseLoader;
  connectedCaseId?: string;
  initialMode?: 'A' | 'B' | 'C';
}

export default function App({
  loadCase,
  loadConnectedCase,
  connectedCaseId = 'case_01',
  initialMode,
}: AppProps) {
  const activeLoader = useCallback(
    () => (loadCase ? loadCase() : loadDemoCase('case-01')),
    [loadCase],
  );
  const {
    data,
    draft,
    busy,
    startedAt,
    loading,
    loadFailed,
    loadError,
    activeId,
    dirty,
    saveStatus,
    notice,
    recordingError,
    showAdvice,
    pendingMode,
    finalConfirmation,
    newDraftConfirmation,
    edit,
    persist,
    requestMode,
    openRecord,
    handleReview,
    add,
    requestFinalisation,
    confirmFinalisation,
    retry,
    cancelModeChange,
    saveAndSwitch,
    discardAndSwitch,
    requestNewDraft,
    cancelNewDraft,
    createBlankDraft,
    cancelFinalisation,
  } = useInvestigation(activeLoader, loadConnectedCase, initialMode);
  const connected = Boolean(loadConnectedCase);
  const conditionBDemo =
    connected && (connectedCaseId === 'case_01_b_demo' || connectedCaseId === 'case_02_b_demo');
  const conditionBDemoCase = connectedCaseId === 'case_02_b_demo' ? 'Case 2' : 'Case 1';
  const [about, setAbout] = useState(false);
  const [brief, setBrief] = useState(false);
  function inspect(id: string) {
    openRecord(id);
    window.requestAnimationFrame(() =>
      document.getElementById('record-inspector')?.focus({ preventScroll: false }),
    );
  }

  return (
    <>
      <a className="skip-link" href="#workspace">
        Skip to investigation
      </a>
      <div className="app-topbar">
        {data && draft && !loading && !loadFailed ? (
          <CaseHeader
            data={data}
            connected={connected}
            mode={draft.mode}
            onModeChange={requestMode}
            onBrief={() => setBrief(true)}
            onAbout={() => setAbout(true)}
          />
        ) : (
          <div className="loading-brand">
            <Icon name="case" size={18} /> COS40005 investigation workspace
          </div>
        )}
      </div>
      <main id="workspace" className="app-shell" tabIndex={-1}>
        <nav className="case-navigation" aria-label="Case navigation">
          <a className="secondary-button" href="/">
            Back to case selection
          </a>
        </nav>
        {loading ? (
          <div className="page-state">
            <Icon name="record" size={28} />
            <h1>Opening the workspace</h1>
            <p role="status">
              {connected && initialMode === 'B'
                ? conditionBDemo
                  ? `Running the configured AI model on one real ${conditionBDemoCase} record. This smoke test is not a full investigation.`
                  : `Analyzing ${connectedCaseId?.replace('_', ' ') ?? 'the case'} in batches with the configured AI provider. This may take a long time; keep this tab open.`
                : connected
                  ? `Opening ${connectedCaseId.replace('_', ' ')} session…`
                  : 'Loading synthetic case records...'}
            </p>
          </div>
        ) : loadFailed ? (
          <div className="page-state">
            <h1>Case unavailable</h1>
            <p role="alert">
              {connected
                ? `Could not open ${connectedCaseId.replace('_', ' ')}. ${loadError || 'Check the backend connection and try again.'}`
                : 'Could not load the demonstration case. No substitute data has been shown.'}
            </p>
            <button type="button" className="primary-button" onClick={retry}>
              Try again
            </button>
          </div>
        ) : data && draft ? (
          <>
            <div className="workspace-toolbar">
              <div>
                <span className="badge badge-neutral">
                  {connected
                    ? conditionBDemo
                      ? 'Condition B one-record smoke test'
                      : `${data.id.replace('_', ' ')} session`
                    : data.provenance === 'local-archive'
                      ? 'Local Case 1 archive'
                      : 'Frontend demo'}
                </span>
                {startedAt && (
                  <span>
                    Started{' '}
                    <time dateTime={startedAt}>{new Date(startedAt).toLocaleTimeString()}</time>
                  </span>
                )}
              </div>
              {conditionBDemo && (
                <p className="notice notice-info" role="note">
                  Development smoke test: only one {conditionBDemoCase} record was analyzed. This
                  output is not a complete investigation or a research result.
                </p>
              )}
              {!connected && data.provenance !== 'local-archive' && <BackendConnection />}
              {draft.mode === 'ai' && (
                <span className="save-status" role="status">
                  {connected ? 'Finalised on server' : 'Read-only demo output'}
                </span>
              )}
            </div>
            {notice && (
              <div
                className={`notice notice-${notice.kind}`}
                role={notice.kind === 'error' ? 'alert' : undefined}
                aria-live={notice.kind === 'info' ? 'polite' : undefined}
              >
                {notice.text}
              </div>
            )}
            {recordingError && (
              <div className="notice notice-error" role="alert">
                One or more investigation actions could not be confirmed by the recording service.
              </div>
            )}
            <div className={`workbench mode-${draft.mode}`}>
              <EvidencePanel
                records={data.evidence}
                activeId={activeId}
                onOpen={openRecord}
                selectedEvidenceIds={draft.evidenceIds}
                onSelectionChange={(ids) => edit({ ...draft, evidenceIds: ids })}
                readOnly={busy || draft.mode === 'ai' || draft.status === 'finalised'}
              />
              <section className="decision-pane" aria-label="Investigation decisions">
                {draft.mode === 'combined' && (
                  <div className="findings-shortcut">
                    <button
                      type="button"
                      className="text-button"
                      onClick={() => {
                        const heading = document.getElementById('findings-title');
                        heading?.scrollIntoView({ block: 'start' });
                        heading?.focus({ preventScroll: true });
                      }}
                    >
                      Jump to findings
                    </button>
                    <span aria-live="polite">
                      {draft.status === 'finalised'
                        ? 'Finalised'
                        : dirty
                          ? 'Unsaved changes'
                          : saveStatus}
                    </span>
                  </div>
                )}
                <div className="decision-scroll">
                  {draft.mode === 'combined' && (
                    <AdvicePanel
                      compact
                      connected={connected}
                      busy={busy}
                      data={data}
                      draft={draft}
                      onInspect={inspect}
                      onReview={handleReview}
                      onShown={connected ? showAdvice : undefined}
                      onAdd={add}
                    />
                  )}
                  {draft.mode === 'ai' ? (
                    <AutomatedOutput data={data} onInspect={inspect} connected={connected} />
                  ) : (
                    <FindingsPanel
                      busy={busy}
                      saveStatus={saveStatus}
                      dirty={dirty}
                      data={data}
                      draft={draft}
                      onChange={edit}
                    />
                  )}
                </div>
                {draft.mode !== 'ai' && (
                  <FindingsActions
                    ready={validateFindings(draft, data).length === 0}
                    connected={connected}
                    busy={busy}
                    locked={draft.status === 'finalised'}
                    onSave={() => persist()}
                    onFinalise={requestFinalisation}
                    onNewDraft={requestNewDraft}
                  />
                )}
              </section>
            </div>
          </>
        ) : null}
      </main>
      {data && (
        <Modal open={brief} onOpenChange={setBrief} title="Case brief" description={data.summary}>
          <dl className="brief-details">
            <div>
              <dt>Case</dt>
              <dd>{data.title}</dd>
            </div>
            <div>
              <dt>Incident type</dt>
              <dd>{data.category}</dd>
            </div>
            <div>
              <dt>Version</dt>
              <dd>{data.version}</dd>
            </div>
            <div>
              <dt>Data</dt>
              <dd>
                {connected
                  ? 'Case 1 Windows event records'
                  : data.provenance === 'local-archive'
                    ? `${data.evidence.length} Windows events from a local encrypted archive`
                    : 'Synthetic records for the frontend demonstration'}
              </dd>
            </div>
          </dl>
          <p className="brief-note">
            {connected
              ? 'Inspect the original records and explain what the evidence supports. Drafts and final reports are saved to the session API in SQLite.'
              : data.provenance === 'local-archive'
                ? 'The archive and extracted events stay in this browser. Findings are saved only in browser storage; this local view has no server advice or AI report.'
                : 'Inspect the original records and explain what the evidence supports. Advice is fixed demonstration text. Demo drafts stay in this browser.'}
          </p>
        </Modal>
      )}
      <Modal
        open={about}
        onOpenChange={setAbout}
        title={
          connected || data?.provenance === 'local-archive'
            ? 'About this case'
            : 'About this frontend demo'
        }
        description="A COS40005 interface increment for team review."
      >
        {connected ? (
          <p>
            Case 1 uses server-backed sessions and findings. Mode B runs the configured AI provider
            and saves its structured report. Mode C shows fixed-rule advice. Reviews are kept while
            this workspace is open.
          </p>
        ) : data?.provenance === 'local-archive' ? (
          <div className="about-copy">
            <p>
              Case 1 evidence is decrypted and processed in this browser. The archive and extracted
              events are not sent to the backend. Human + AI mode uses evidence-linked browser-local
              rules to provide suggestions; no model is run.
            </p>
            <p>
              Draft findings and review choices are stored in this browser. AI-only mode requires a
              connected session and is unavailable for local archives.
            </p>
          </div>
        ) : (
          <div className="about-copy">
            <p>
              Explore one synthetic case in human-only, AI-only and human plus AI modes. All AI
              advice is fixed demonstration text.
            </p>
            <p>
              Drafts are stored only in this browser. Clearing site data removes them. This frontend
              does not connect to an AI service, collect participant telemetry or submit reports.
            </p>
            <p>
              Phi's backend will provide actual case loading, persistence, mode enforcement and
              model integration after the team agrees the contract.
            </p>
          </div>
        )}
        <div className="modal-actions">
          <button type="button" className="primary-button" onClick={() => setAbout(false)}>
            Back to workspace
          </button>
        </div>
      </Modal>
      <Modal
        open={pendingMode !== null}
        onOpenChange={(open) => {
          if (!open) cancelModeChange();
        }}
        title="Unsaved changes"
        description="Your current draft has unsaved changes. Each workflow mode has its own saved browser draft."
      >
        {notice?.kind === 'error' && (
          <p className="notice notice-error" role="alert">
            {notice.text}
          </p>
        )}
        <div className="modal-actions">
          <button type="button" className="text-button" onClick={cancelModeChange}>
            Keep working
          </button>
          <button type="button" className="secondary-button" onClick={discardAndSwitch}>
            Discard and switch
          </button>
          <button type="button" className="primary-button" onClick={saveAndSwitch}>
            Save and switch
          </button>
        </div>
      </Modal>
      <Modal
        open={finalConfirmation}
        onOpenChange={(open) => {
          if (!open) cancelFinalisation();
        }}
        title="Finalise your findings?"
        description={
          connected
            ? 'This submits your final report to the session API and locks it. Review your reasoning and citations before confirming.'
            : 'This saves a read-only copy in this browser. Nothing is submitted to a server. Review your reasoning and supporting records before confirming.'
        }
      >
        <div className="modal-actions">
          <button type="button" className="secondary-button" onClick={cancelFinalisation}>
            Keep editing
          </button>
          <button type="button" className="primary-button" onClick={confirmFinalisation}>
            Confirm finalisation
          </button>
        </div>
      </Modal>
      <Modal
        open={newDraftConfirmation}
        onOpenChange={(open) => {
          if (!open) cancelNewDraft();
        }}
        title="Start a new draft?"
        description="This opens a blank draft. Your finalised copy stays saved until you save again, which replaces the local copy."
      >
        <div className="modal-actions">
          <button type="button" className="secondary-button" onClick={cancelNewDraft}>
            Keep finalised copy
          </button>
          <button type="button" className="primary-button" onClick={createBlankDraft}>
            Create blank draft
          </button>
        </div>
      </Modal>
    </>
  );
}
