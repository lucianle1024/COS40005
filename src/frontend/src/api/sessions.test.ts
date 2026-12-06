import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { openCaseOne, openConnectedCase } from './sessions';

const report = {
  scenario_id: 'case_01',
  scenario_version: '1.0',
  condition: 'B',
  model: 'nvidia/nemotron-3-ultra-550b-a55b:free',
  prompt_version: 'condition-b-v4',
  run_duration_ms: 13292,
  summary: 'Synthetic model summary.',
  reported_iocs: [
    {
      type: 'sha1',
      value: 'a'.repeat(40),
      evidence_ids: ['EVENT-1'],
      confidence: 'Medium',
    },
  ],
  timeline: [
    {
      timestamp: 'Unknown',
      description: 'Synthetic connection attempt',
      evidence_ids: ['EVENT-1'],
    },
  ],
  recommended_actions: ['Review the related records.'],
};

function jsonResponse(body: object): Response {
  return {
    ok: true,
    json: async () => body,
  } as Response;
}

function errorResponse(status: number, detail: string): Response {
  return {
    ok: false,
    status,
    json: async () => ({ detail }),
  } as Response;
}

describe('connected Condition B session loading', () => {
  beforeEach(() => {
    sessionStorage.clear();
    vi.stubGlobal('crypto', { randomUUID: () => 'synthetic-attempt-key' });
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it('runs the configured cloud model, maps its structured report, and allows time for inference', async () => {
    const calls: { url: string; init?: RequestInit }[] = [];
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        calls.push({ url, init });
        if (url.endsWith('/sessions/case-01')) {
          return jsonResponse({
            id: 'case_01',
            version: '1.0',
            title: 'Synthetic case',
            evidence: [
              {
                id: 'EVENT-1',
                text: '{"EventID":1,"SourceName":"Synthetic log"}',
              },
            ],
          });
        }
        if (url.endsWith('/sessions')) {
          return jsonResponse({
            id: 'session-1',
            mode: 'B',
            status: 'active',
            started_at: '2026-12-04T00:00:00Z',
            completed_at: null,
            findings: null,
          });
        }
        if (url.endsWith('/sessions/session-1/complete-ai')) {
          return jsonResponse({
            id: 'session-1',
            mode: 'B',
            status: 'finalised',
            started_at: '2026-12-04T00:00:00Z',
            completed_at: '2026-12-04T00:00:13Z',
            findings: report,
          });
        }
        throw new Error(`Unexpected request: ${url}`);
      }),
    );
    const timeout = vi.spyOn(AbortSignal, 'timeout');

    const result = await openCaseOne('B');

    expect(result.data.conditionBReport).toEqual({
      model: 'nvidia/nemotron-3-ultra-550b-a55b:free',
      promptVersion: 'condition-b-v4',
      runDurationMs: 13292,
      summary: 'Synthetic model summary.',
      reportedIocs: [
        {
          type: 'sha1',
          value: 'a'.repeat(40),
          evidenceIds: ['EVENT-1'],
          confidence: 'Medium',
        },
      ],
      timeline: [
        {
          timestamp: 'Unknown',
          description: 'Synthetic connection attempt',
          evidenceIds: ['EVENT-1'],
        },
      ],
      recommendedActions: ['Review the related records.'],
    });
    expect(result.data.automatedAssessment.evidenceIds).toEqual(['EVENT-1']);
    expect(result.draft.mode).toBe('ai');
    expect(result.draft.status).toBe('finalised');
    expect(calls.map((call) => call.url)).toHaveLength(3);
    expect(timeout).toHaveBeenCalledWith(14400000);
  });

  it('retries an active AI session after another completion attempt conflicts', async () => {
    let completionAttempts = 0;
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith('/sessions/case-01')) {
          return jsonResponse({
            id: 'case_01',
            version: '1.0',
            title: 'Synthetic case',
            evidence: [{ id: 'EVENT-1', text: '{"EventID":1}' }],
          });
        }
        if (url.endsWith('/sessions')) {
          return jsonResponse({
            id: 'session-1',
            mode: 'B',
            status: 'active',
            started_at: '2026-12-04T00:00:00Z',
            completed_at: null,
            findings: null,
          });
        }
        if (url.endsWith('/sessions/session-1/complete-ai')) {
          completionAttempts += 1;
          if (completionAttempts === 1) {
            return errorResponse(
              409,
              'Condition B completion is already in progress for this session.',
            );
          }
          return jsonResponse({
            id: 'session-1',
            mode: 'B',
            status: 'finalised',
            started_at: '2026-12-04T00:00:00Z',
            completed_at: '2026-12-04T00:00:13Z',
            findings: report,
          });
        }
        if (url.endsWith('/sessions/session-1')) {
          return jsonResponse({
            id: 'session-1',
            mode: 'B',
            status: 'active',
            started_at: '2026-12-04T00:00:00Z',
            completed_at: null,
            findings: null,
          });
        }
        throw new Error(`Unexpected request: ${url}`);
      }),
    );

    const result = await openCaseOne('B');

    expect(completionAttempts).toBe(2);
    expect(result.draft.status).toBe('finalised');
    expect(result.data.conditionBReport?.summary).toBe('Synthetic model summary.');
  });

  it('connects the one-record demo to its own AI-only session', async () => {
    const calls: { url: string; init?: RequestInit }[] = [];
    const demoReport = {
      ...report,
      scenario_id: 'case_01_b_demo',
      scenario_version: 'demo-1',
    };
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        calls.push({ url, init });
        if (url.endsWith('/sessions/case-01-b-demo')) {
          return jsonResponse({
            id: 'case_01_b_demo',
            version: 'demo-1',
            title: 'Case 1 Condition B smoke test (one record)',
            evidence: [{ id: 'EVENT-1', text: '{"EventID":1}' }],
          });
        }
        if (url.endsWith('/sessions')) {
          return jsonResponse({
            id: 'demo-session',
            mode: 'B',
            status: 'active',
            started_at: '2026-12-04T00:00:00Z',
            completed_at: null,
            findings: null,
          });
        }
        if (url.endsWith('/sessions/demo-session/complete-ai')) {
          return jsonResponse({
            id: 'demo-session',
            mode: 'B',
            status: 'finalised',
            started_at: '2026-12-04T00:00:00Z',
            completed_at: '2026-12-04T00:00:13Z',
            findings: demoReport,
          });
        }
        throw new Error(`Unexpected request: ${url}`);
      }),
    );

    const result = await openConnectedCase('case_01_b_demo', 'B');

    expect(calls.map((call) => call.url)).toEqual([
      expect.stringContaining('/sessions/case-01-b-demo'),
      expect.stringContaining('/sessions'),
      expect.stringContaining('/sessions/demo-session/complete-ai'),
    ]);
    expect(JSON.parse(String(calls[1].init?.body))).toMatchObject({
      case_id: 'case_01_b_demo',
      case_version: 'demo-1',
      mode: 'B',
    });
    expect(result.data.id).toBe('case_01_b_demo');
    expect(result.data.evidence).toHaveLength(1);
    expect(result.data.conditionBReport?.summary).toBe('Synthetic model summary.');
  });

  it('connects the Case 2 one-record smoke test to its own AI-only session', async () => {
    const calls: { url: string; init?: RequestInit }[] = [];
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        calls.push({ url, init });
        if (url.endsWith('/sessions/cases/case_02_b_demo')) {
          return jsonResponse({
            id: 'case_02_b_demo',
            version: 'demo-1',
            title: 'Case 2 Condition B smoke test (one record)',
            evidence: [{ id: 'EVENT-1', text: '{"EventID":4769}' }],
          });
        }
        if (url.endsWith('/sessions')) {
          return jsonResponse({
            id: 'case-2-demo-session',
            mode: 'B',
            status: 'active',
            started_at: '2026-12-04T00:00:00Z',
            completed_at: null,
            findings: null,
          });
        }
        if (url.endsWith('/sessions/case-2-demo-session/complete-ai')) {
          return jsonResponse({
            id: 'case-2-demo-session',
            mode: 'B',
            status: 'finalised',
            started_at: '2026-12-04T00:00:00Z',
            completed_at: '2026-12-04T00:00:13Z',
            findings: {
              ...report,
              scenario_id: 'case_02_b_demo',
              scenario_version: 'demo-1',
            },
          });
        }
        throw new Error(`Unexpected request: ${url}`);
      }),
    );

    const result = await openConnectedCase('case_02_b_demo', 'B');

    expect(calls.map((call) => call.url)).toEqual([
      expect.stringContaining('/sessions/cases/case_02_b_demo'),
      expect.stringContaining('/sessions'),
      expect.stringContaining('/sessions/case-2-demo-session/complete-ai'),
    ]);
    expect(JSON.parse(String(calls[1].init?.body))).toMatchObject({
      case_id: 'case_02_b_demo',
      case_version: 'demo-1',
      mode: 'B',
    });
    expect(result.data.id).toBe('case_02_b_demo');
    expect(result.data.evidence).toHaveLength(1);
    expect(result.data.conditionBReport?.summary).toBe('Synthetic model summary.');
  });
});

describe('connected sessions for other repository cases', () => {
  beforeEach(() => {
    sessionStorage.clear();
    vi.stubGlobal('crypto', { randomUUID: () => 'synthetic-attempt-key' });
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it.each([
    {
      caseId: 'case_02',
      title: 'Suspicious Active Directory Activity',
      event: {
        EventID: 4769,
        Category: 'Kerberos service ticket requested',
        SourceName: 'Microsoft-Windows-Security-Auditing',
        '@timestamp': '2020-10-22 08:29:48.785000+00:00',
      },
      evidenceId: 'EVENT-1',
    },
    {
      caseId: 'case_03',
      title: 'Endpoint Configuration Activity Review',
      event: {
        EvidenceID: 'E001',
        EventID: 4648,
        SourceName: 'Microsoft-Windows-Security-Auditing',
        EventTime: '2021-06-18T12:35:12.062Z',
      },
      evidenceId: 'E001',
    },
  ])(
    'opens $caseId and loads its repository evidence',
    async ({ caseId, title, event, evidenceId }) => {
      const calls: string[] = [];
      vi.stubGlobal(
        'fetch',
        vi.fn(async (input: RequestInfo | URL) => {
          const url = String(input);
          calls.push(url);
          if (url.endsWith(`/sessions/cases/${caseId}`)) {
            return jsonResponse({
              id: caseId,
              version: '1.0',
              title,
              evidence: [{ id: evidenceId, text: JSON.stringify(event) }],
            });
          }
          if (url.endsWith('/sessions')) {
            return jsonResponse({
              id: `session-${caseId}`,
              mode: 'A',
              status: 'active',
              started_at: '2026-12-04T00:00:00Z',
              completed_at: null,
              findings: null,
            });
          }
          throw new Error(`Unexpected request: ${url}`);
        }),
      );

      const result = await openConnectedCase(caseId, 'A');

      expect(calls[0]).toContain(`/sessions/cases/${caseId}`);
      expect(result.data.provenance).toBe('repository');
      expect(result.data.title).toBe(title);
      expect(result.data.evidence[0]).toMatchObject({
        id: evidenceId,
        timestamp: caseId === 'case_03' ? '2021-06-18T12:35:12Z' : '2020-10-22T08:29:48Z',
      });
    },
  );
});
