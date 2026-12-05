import { describe, expect, it } from 'vitest';
import { mapLocalCaseEvidence } from './case-archive';

describe('local case archive adapter', () => {
  it('maps Case 1 and Case 2 event arrays', () => {
    const event = {
      EventID: 4104,
      Category: 'PowerShell script block',
      SourceName: 'Microsoft-Windows-PowerShell',
      Channel: 'Windows PowerShell',
      '@timestamp': '2020-09-04T20:09:40.845000+00:00',
      Message: 'script content',
    };

    for (const caseId of ['case_01', 'case_02'] as const) {
      const result = mapLocalCaseEvidence(caseId, [event]);
      expect(result.id).toBe(caseId);
      expect(result.provenance).toBe('local-archive');
      expect(result.evidence[0]).toMatchObject({
        id: 'E001',
        title: 'PowerShell script block',
        kind: 'Endpoint',
        timestamp: '2020-09-04T20:09:40Z',
        source: 'Microsoft-Windows-PowerShell / Windows PowerShell',
      });
      expect(result.evidence[0].content).toContain('script content');
    }
  });

  it('maps the Case 3 metadata/events envelope and keeps stable evidence IDs', () => {
    const result = mapLocalCaseEvidence('case_03', {
      metadata: { tool: 'Case 3 workflow' },
      events: [
        {
          EvidenceID: 'E017',
          EventID: 4648,
          EventTime: '2021-06-18T12:35:12.062Z',
          Hostname: 'CLIENT2',
        },
      ],
    });

    expect(result.id).toBe('case_03');
    expect(result.evidence[0].id).toBe('E017');
    expect(result.evidence[0].timestamp).toBe('2021-06-18T12:35:12Z');
  });

  it('rejects malformed evidence and events without timestamps', () => {
    expect(() => mapLocalCaseEvidence('case_01', { events: 'invalid' })).toThrow(/event array/i);
    expect(() => mapLocalCaseEvidence('case_02', [{ EventID: 1 }])).toThrow(/timestamp/i);
  });
});
