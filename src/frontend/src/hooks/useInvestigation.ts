import { useCallback, useEffect, useRef, useState } from 'react';
import type { ConnectedCaseLoader } from '../api/sessions';
import type { InvestigationCase } from '../api/generated';
import { loadDraft, saveDraft } from '../storage/local-drafts';
import {
  addAdviceToDraft,
  createDraft,
  finaliseDraft,
  reviewAdvice,
  validateFindings,
} from '../state/investigation';
import type { InvestigationDraft, ReviewDecision, WorkflowMode } from '../state/investigation';

export type CaseLoader = () => Promise<InvestigationCase>;
type Notice = { kind: 'error' | 'info'; text: string } | null;

export function useInvestigation(
  loadCase: CaseLoader,
  loadConnectedCase?: ConnectedCaseLoader,
  initialMode?: 'A' | 'B' | 'C',
) {
  const [connected, setConnected] = useState<Awaited<ReturnType<ConnectedCaseLoader>> | null>(null);
  const [busy, setBusy] = useState(false);
  const writing = useRef(false);
  const [data, setData] = useState<InvestigationCase | null>(null);
  const [draft, setDraft] = useState<InvestigationDraft | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadFailed, setLoadFailed] = useState(false);
  const [loadError, setLoadError] = useState('');
  const [attempt, setAttempt] = useState(0);
  const [activeId, setActiveId] = useState('');
  const [dirty, setDirty] = useState(false);
  const [saveStatus, setSaveStatus] = useState('Not saved');
  const [notice, setNotice] = useState<Notice>(null);
  const [recordingError, setRecordingError] = useState(false);
  const [pendingMode, setPendingMode] = useState<WorkflowMode | null>(null);
  const [finalConfirmation, setFinalConfirmation] = useState(false);
  const [newDraftConfirmation, setNewDraftConfirmation] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setLoadFailed(false);
    setLoadError('');
    const load = loadConnectedCase
      ? loadConnectedCase().then((session) => ({ result: session.data, session }))
      : loadCase().then((result) => ({ result, session: null }));
    load
      .then(({ result, session }) => {
        if (cancelled) return;
        setConnected(session);
        if (session) {
          setData(result);
          setDraft(session.draft);
          setActiveId(result.evidence[0]?.id ?? '');
          setDirty(false);
          setSaveStatus(
            session.draft.status === 'finalised'
              ? 'Finalised on server'
              : session.hasFindings
                ? 'Saved on server'
                : 'Not saved',
          );
          setNotice(null);
          return;
        }
        const defaultMode = initialMode
          ? ({ A: 'human', B: 'ai', C: 'combined' } as const)[initialMode]
          : result.provenance === 'local-archive'
            ? 'human'
            : 'combined';
        const saved = loadDraft(result, defaultMode);
        setData(result);
        setDraft(saved.ok && saved.value ? saved.value : createDraft(result, defaultMode));
        setActiveId(result.evidence[0]?.id ?? '');
        setDirty(false);
        setSaveStatus(
          saved.ok && saved.value
            ? saved.value.status === 'finalised'
              ? 'Finalised in this browser'
              : 'Saved in this browser'
            : 'Not saved',
        );
        setNotice(saved.ok ? null : { kind: 'error', text: saved.error });
      })
      .catch((error: unknown) => {
        if (!cancelled) {
          setLoadFailed(true);
          setLoadError(error instanceof Error ? error.message : 'Unexpected error opening case.');
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [loadCase, loadConnectedCase, initialMode, attempt]);

  useEffect(() => {
    if (!dirty) return;
    const warn = (event: BeforeUnloadEvent) => {
      event.preventDefault();
      event.returnValue = '';
    };
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [dirty]);

  function edit(next: InvestigationDraft) {
    if (writing.current || !draft || draft.mode === 'ai' || draft.status === 'finalised') return;
    setDraft(next);
    setDirty(true);
    setSaveStatus('Unsaved changes');
    setNotice(null);
  }
  function persist(next = draft): boolean {
    if (!data || !next) return false;
    if (connected) {
      if (writing.current) return false;
      writing.current = true;
      setBusy(true);
      setNotice(null);
      void connected
        .save(next)
        .then((saved) => {
          setDraft(saved);
          setDirty(false);
          setSaveStatus(saved.status === 'finalised' ? 'Finalised on server' : 'Saved on server');
        })
        .catch((error: Error) => setNotice({ kind: 'error', text: error.message }))
        .finally(() => {
          writing.current = false;
          setBusy(false);
        });
      return false;
    }
    const result = saveDraft(data, next.mode, next);
    if (!result.ok) {
      setNotice({ kind: 'error', text: result.error });
      return false;
    }
    setDraft(result.value);
    setDirty(false);
    setNotice(null);
    setSaveStatus(
      next.status === 'finalised' ? 'Finalised in this browser' : 'Saved in this browser',
    );
    return true;
  }
  function switchMode(mode: WorkflowMode) {
    if (!data) return;
    const saved = loadDraft(data, mode);
    setDraft(saved.ok && saved.value ? saved.value : createDraft(data, mode));
    setDirty(false);
    setPendingMode(null);
    setSaveStatus(
      mode === 'ai'
        ? 'Read-only demo output'
        : saved.ok && saved.value
          ? saved.value.status === 'finalised'
            ? 'Finalised in this browser'
            : 'Saved in this browser'
          : 'Not saved',
    );
    setNotice(saved.ok ? null : { kind: 'error', text: saved.error });
  }
  function requestMode(mode: WorkflowMode) {
    if (connected || !draft || mode === draft.mode) return;
    if (data?.provenance === 'local-archive' && mode === 'ai') {
      setNotice({
        kind: 'info',
        text: 'AI-only mode requires a connected session. Human + AI uses browser-local rule suggestions here.',
      });
      return;
    }
    if (dirty) setPendingMode(mode);
    else switchMode(mode);
  }
  const showAdvice = useCallback(
    (id: string) => {
      if (connected && draft?.mode === 'combined' && draft.status === 'draft' && !writing.current) {
        void connected.recordAdviceShown(id).catch(() => setRecordingError(true));
      }
    },
    [connected, draft?.mode, draft?.status],
  );

  function handleReview(id: string, decision: ReviewDecision, revision = '', record = true) {
    if (!draft) return;
    try {
      const reviewed = reviewAdvice(draft, id, decision, revision);
      if (connected) {
        if (writing.current) return;
        edit(reviewed);
        if (record) {
          void connected.recordAdviceReview(id, decision).catch(() => setRecordingError(true));
        }
      } else {
        edit(reviewed);
      }
    } catch (error) {
      setNotice({ kind: 'error', text: (error as Error).message });
    }
  }
  function add(id: string) {
    if (!draft || !data) return;
    try {
      edit(addAdviceToDraft(draft, data, id));
      setNotice({
        kind: 'info',
        text:
          id +
          ' added to Your findings. Text and available source IDs were copied. Your assessment is unchanged; review the citations yourself.',
      });
    } catch (error) {
      setNotice({ kind: 'error', text: (error as Error).message });
    }
  }
  function requestFinalisation() {
    if (!draft || !data) return;
    const errors = validateFindings(draft, data);
    if (errors.length) {
      setNotice({ kind: 'error', text: errors.join(' ') });
      return;
    }
    setNotice(null);
    setFinalConfirmation(true);
  }
  function confirmFinalisation() {
    if (!draft || !data) return;
    try {
      persist(finaliseDraft(draft, data));
    } catch (error) {
      setNotice({ kind: 'error', text: (error as Error).message });
    }
    setFinalConfirmation(false);
  }

  function saveAndSwitch() {
    if (pendingMode && persist()) switchMode(pendingMode);
  }
  function discardAndSwitch() {
    if (pendingMode) switchMode(pendingMode);
  }
  function createBlankDraft() {
    if (data && draft) {
      setDraft(createDraft(data, draft.mode));
      setDirty(true);
      setSaveStatus('Unsaved changes');
      setNotice(null);
    }
    setNewDraftConfirmation(false);
  }
  return {
    data,
    draft,
    busy,
    startedAt: connected?.startedAt,
    loading,
    loadFailed,
    loadError,
    activeId,
    dirty,
    saveStatus,
    notice,
    recordingError,
    pendingMode,
    finalConfirmation,
    newDraftConfirmation,
    edit,
    persist,
    requestMode,
    showAdvice,
    handleReview,
    add,
    requestFinalisation,
    confirmFinalisation,
    saveAndSwitch,
    discardAndSwitch,
    createBlankDraft,
    openRecord(id: string) {
      setActiveId(id);
      if (connected && draft?.mode !== 'ai' && draft?.status === 'draft' && !writing.current) {
        void connected.recordEvidenceView(id).catch(() => setRecordingError(true));
      }
    },
    retry: () => setAttempt((value) => value + 1),
    cancelModeChange: () => setPendingMode(null),
    cancelFinalisation: () => setFinalConfirmation(false),
    requestNewDraft: () => setNewDraftConfirmation(true),
    cancelNewDraft: () => setNewDraftConfirmation(false),
  };
}
