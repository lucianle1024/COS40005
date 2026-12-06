import { validateAdvice } from './case-validator';
import { apiBaseUrl } from './health';
import type { AdviceItem, InvestigationCase } from './generated';
import { createDraft } from '../state/investigation';
import type { InvestigationDraft, ReviewDecision, WorkflowMode } from '../state/investigation';

type Mode = 'A' | 'B' | 'C';
type CaseInput = {
  id: string;
  version: string;
  title: string;
  category?: string;
  evidence: { id: string; text: string }[];
};
type Findings = {
  classification: InvestigationDraft['classification'];
  reasoning: string;
  evidence_ids: string[];
  reviews?: InvestigationDraft['reviews'];
};
type Assessment = {
  label: InvestigationDraft['classification'];
  rationale: string;
  supporting_evidence: string[];
  prototype: string;
};
type ConditionBResult = {
  scenario_id: string;
  scenario_version: string;
  condition: 'B';
  model: string;
  prompt_version: string;
  run_duration_ms: number;
  summary: string;
  reported_iocs: {
    type: 'ip' | 'domain' | 'md5' | 'sha1' | 'sha256';
    value: string;
    evidence_ids: string[];
    confidence: 'High' | 'Medium' | 'Low';
  }[];
  timeline: {
    timestamp: string;
    description: string;
    evidence_ids: string[];
  }[];
  recommended_actions: string[];
};
const CONDITION_B_TIMEOUT_MS = 14_400_000;
type AdviceResponse = Omit<AdviceItem, 'evidenceIds'> & { evidence_ids: string[] };
type AdviceEnvelope = {
  claims: AdviceResponse[];
  metadata: { model: string; prompt_version: string; latency_ms: number };
};
type Session = {
  case_id: string;
  id: string;
  mode: Mode;
  status: InvestigationDraft['status'] | 'active';
  started_at: string;
  completed_at: string | null;
  findings: Findings | Assessment | ConditionBResult | null;
};

class SessionConflictError extends Error {
  constructor(
    readonly detail: string,
    message: string,
  ) {
    super(message);
    this.name = 'SessionConflictError';
  }
}

const workflow: Record<Mode, WorkflowMode> = { A: 'human', B: 'ai', C: 'combined' };
export const activeCaseSessionKey = 'cos40005.case-one.active-session';

async function request<T>(path: string, body?: object, timeoutMs = 10000): Promise<T> {
  const signal = AbortSignal.timeout(timeoutMs);
  try {
    const response = await fetch(apiBaseUrl + path, {
      cache: 'no-store',
      signal,
      ...(body && {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      }),
    });
    if (!response.ok) {
      const error = await response.json().catch(() => null);
      if (response.status === 409) {
        const detail =
          typeof error?.detail === 'string' ? error.detail : 'Session API returned HTTP 409';
        const isFindingsWrite = body !== undefined && /\/(draft|finalise)$/.test(path);
        throw new SessionConflictError(
          detail,
          isFindingsWrite
            ? 'The session has changed on the server. Your unsaved edits are still here. Copy them before reloading to see the server version.'
            : detail,
        );
      }
      throw new Error(
        typeof error?.detail === 'string'
          ? error.detail
          : 'Session API returned HTTP ' + response.status,
      );
    }
    return (await response.json()) as T;
  } catch (error) {
    if (signal.aborted)
      throw new Error('The session request timed out. Check the connection and try again.');
    throw error;
  }
}

function restoreDraft(data: InvestigationCase, session: Session): InvestigationDraft {
  const draft = createDraft(data, workflow[session.mode]);
  const findings = session.findings;
  if (findings && 'reasoning' in findings) {
    draft.classification = findings.classification;
    draft.reasoning = findings.reasoning;
    draft.evidenceIds = findings.evidence_ids;
    draft.reviews = findings.reviews ?? {};
  }
  if (session.status === 'finalised') {
    draft.status = 'finalised';
    draft.finalisedAt = session.completed_at ?? undefined;
  }
  return draft;
}

export async function openConnectedCase(
  caseId: string,
  mode: Mode,
  sessionId: string | null = null,
) {
  if (caseId === 'case_01') sessionId ??= sessionStorage.getItem(activeCaseSessionKey);
  if (sessionId !== null && !/^[0-9a-f]{32}$/.test(sessionId)) {
    throw new Error('Invalid session identifier.');
  }
  const restored = sessionId ? await request<Session>('/sessions/' + sessionId) : null;
  if (restored) mode = restored.mode;
  if (restored && restored.case_id !== caseId) throw new Error('Session belongs to another case.');
  const casePath =
    caseId === 'case_01'
      ? '/sessions/case-01'
      : caseId === 'case_01_b_demo'
        ? '/sessions/case-01-b-demo'
        : '/sessions/cases/' + encodeURIComponent(caseId);
  const input = await request<CaseInput>(casePath);
  const key = 'cos40005.attempt:' + input.id + ':' + input.version + ':' + mode;
  let attemptKey = sessionStorage.getItem(key);
  if (!attemptKey) {
    attemptKey = crypto.randomUUID();
    sessionStorage.setItem(key, attemptKey);
  }
  let session =
    restored ??
    (await request<Session>('/sessions', {
      case_id: input.id,
      case_version: input.version,
      mode,
      attempt_key: attemptKey,
    }));
  const sessionUrl = new URL(window.location.href);
  sessionUrl.searchParams.delete('mode');
  sessionUrl.searchParams.set('session', session.id);
  window.history.replaceState(null, '', sessionUrl);
  if (mode === 'B' && session.status === 'active') {
    try {
      session = await request<Session>(
        '/sessions/' + session.id + '/complete-ai',
        {},
        CONDITION_B_TIMEOUT_MS,
      );
    } catch (error) {
      const current = await request<Session>('/sessions/' + session.id);
      if (current.status === 'finalised') {
        session = current;
      } else if (
        error instanceof SessionConflictError &&
        error.detail === 'Condition B completion is already in progress for this session.' &&
        current.mode === 'B' &&
        current.status === 'active'
      ) {
        session = await request<Session>(
          '/sessions/' + session.id + '/complete-ai',
          {},
          CONDITION_B_TIMEOUT_MS,
        );
      } else {
        throw error;
      }
    }
  }
  const path = '/sessions/' + session.id;
  if (session.status === 'active') {
    if (caseId === 'case_01') sessionStorage.setItem(activeCaseSessionKey, session.id);
  } else {
    if (sessionStorage.getItem(activeCaseSessionKey) === session.id)
      sessionStorage.removeItem(activeCaseSessionKey);
    sessionStorage.removeItem(key);
  }
  const advice =
    mode === 'C'
      ? validateAdvice(
          (await request<AdviceEnvelope>(path + '/advice')).claims.map(
            ({ evidence_ids, ...claim }) => ({
              ...claim,
              evidenceIds: evidence_ids,
            }),
          ),
        )
      : [];
  const assessment = session.findings && 'label' in session.findings ? session.findings : null;
  const conditionB =
    session.findings && 'prompt_version' in session.findings ? session.findings : null;
  const conditionBEvidenceIds = conditionB
    ? [
        ...new Set([
          ...conditionB.reported_iocs.flatMap((ioc) => ioc.evidence_ids),
          ...conditionB.timeline.flatMap((event) => event.evidence_ids),
        ]),
      ]
    : [];
  const data: InvestigationCase = {
    id: input.id,
    version: input.version,
    title: input.title,
    category: input.category ?? 'Windows security events',
    provenance: 'repository',
    summary: `Review the Windows security evidence for ${input.title}.`,
    evidence: input.evidence.map((record) => {
      const event = JSON.parse(record.text) as {
        EventID?: number | string;
        EvidenceID?: string;
        Category?: string;
        SourceName?: string;
        Channel?: string;
        '@timestamp'?: string;
        TimeCreated?: string;
        EventTime?: string;
      };
      const rawTimestamp = event['@timestamp'] ?? event.TimeCreated ?? event.EventTime ?? '';
      const parsedTimestamp = new Date(rawTimestamp);
      const timestamp = Number.isFinite(parsedTimestamp.getTime())
        ? `${parsedTimestamp.toISOString().slice(0, 19)}Z`
        : '';
      return {
        id: record.id,
        title: event.Category || 'Windows Event ' + (event.EventID ?? record.id),
        kind: 'Endpoint' as const,
        timestamp,
        source:
          [event.SourceName, event.Channel].filter(Boolean).join(' / ') || 'Windows event log',
        content: record.text,
        indicators: [],
      };
    }),
    advice,
    automatedAssessment: {
      classification: assessment?.label ?? 'undetermined',
      rationale:
        conditionB?.summary ??
        assessment?.rationale ??
        'No automated assessment is available for this mode.',
      evidenceIds: conditionB ? conditionBEvidenceIds : (assessment?.supporting_evidence ?? []),
      limitations: conditionB
        ? [
            'This is an AI-generated local-model analysis, not a verified conclusion.',
            'A valid evidence ID confirms the record exists, not that it supports the claim.',
            'This read-only baseline does not include analyst review.',
          ]
        : [
            'This assessment uses fixed rules. Its confidence value is a rule score, not a calibrated probability.',
            ...(assessment?.prototype === 'fixed-rule-v1'
              ? [
                  'This saved assessment uses the original rules. Verify its explanation against the evidence.',
                ]
              : []),
          ],
    },
    conditionBReport: conditionB
      ? {
          model: conditionB.model,
          promptVersion: conditionB.prompt_version,
          runDurationMs: conditionB.run_duration_ms,
          summary: conditionB.summary,
          reportedIocs: conditionB.reported_iocs.map((ioc) => ({
            type: ioc.type,
            value: ioc.value,
            evidenceIds: ioc.evidence_ids,
            confidence: ioc.confidence,
          })),
          timeline: conditionB.timeline.map((event) => ({
            timestamp: event.timestamp,
            description: event.description,
            evidenceIds: event.evidence_ids,
          })),
          recommendedActions: conditionB.recommended_actions,
        }
      : undefined,
  };
  function eventFields(target: string) {
    const openedAt = new Date();
    return {
      event_id: crypto.randomUUID(),
      session_id: session.id,
      occurred_at_utc: openedAt.toISOString(),
      elapsed_ms: Math.max(0, openedAt.getTime() - Date.parse(session.started_at)),
      ui_target: target,
    };
  }
  const pending = new Set<Promise<unknown>>();
  function track<T>(work: Promise<T>): Promise<T> {
    const tracked = work.finally(() => pending.delete(tracked));
    pending.add(tracked);
    return tracked;
  }
  const exposures = new Map<
    string,
    {
      fields: ReturnType<typeof eventFields>;
      delivery?: Promise<unknown>;
    }
  >();
  function recordAdviceShown(id: string) {
    const exposure = exposures.get(id) ?? { fields: eventFields('advice:' + id) };
    exposures.set(id, exposure);
    exposure.delivery ??= track(
      request('/events', {
        ...exposure.fields,
        event_type: 'ai_suggestion_shown',
        metadata: { suggestion_id: id },
      }).catch((error: unknown) => {
        exposure.delivery = undefined;
        throw error;
      }),
    );
    return exposure.delivery;
  }
  let lastReview = Promise.resolve();
  return {
    data,
    draft: restoreDraft(data, session),
    hasFindings: session.findings !== null,
    startedAt: session.started_at,
    recordEvidenceView(id: string) {
      return track(
        request('/events', {
          ...eventFields('evidence:' + id),
          event_type: 'evidence_view',
          metadata: { evidence_id: id },
        }),
      );
    },
    recordAdviceShown,
    recordAdviceReview(id: string, decision: ReviewDecision) {
      const shown = recordAdviceShown(id);
      const payload = {
        ...eventFields('advice:' + id),
        suggestion_id: id,
        decision: decision === 'revise' ? 'modify' : decision,
      };
      const delivery = track(
        Promise.allSettled([lastReview, shown]).then(async ([, exposure]) => {
          if (exposure.status === 'rejected') throw exposure.reason;
          await request('/decisions', payload);
        }),
      );
      lastReview = delivery.catch(() => {});
      return delivery;
    },
    async save(draft: InvestigationDraft): Promise<InvestigationDraft> {
      const final = draft.status === 'finalised';
      if (final) await Promise.allSettled(pending);
      const result = await request<Session>(path + (final ? '/finalise' : '/draft'), {
        classification: draft.classification,
        reasoning: draft.reasoning,
        evidence_ids: draft.evidenceIds,
        ...(mode === 'C' && { reviews: draft.reviews }),
      });
      if (final && sessionStorage.getItem(activeCaseSessionKey) === session.id) {
        sessionStorage.removeItem(activeCaseSessionKey);
        sessionStorage.removeItem(key);
      }
      return restoreDraft(data, result);
    },
  };
}

export const openCaseOne = (mode: Mode) => openConnectedCase('case_01', mode);

export type ConnectedCaseLoader = () => ReturnType<typeof openCaseOne>;
