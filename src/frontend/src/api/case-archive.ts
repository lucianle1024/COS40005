import type { InvestigationCase } from './generated';
import { validateCase } from './case-validator';
import { createLocalAdvice } from './local-advice';

export const LOCAL_CASES = {
  case_01: {
    title: 'Endpoint Script Execution Alert',
    category: 'Windows event investigation',
    evidenceFile: 'case_01_evidence.json',
  },
  case_02: {
    title: 'Suspicious Active Directory Activity',
    category: 'Windows event investigation',
    evidenceFile: 'case_02_evidence.json',
  },
  case_03: {
    title: 'Endpoint Configuration Activity Review',
    category: 'Windows event investigation',
    evidenceFile: 'case_03_evidence.json',
  },
} as const;

export type LocalCaseId = keyof typeof LOCAL_CASES;
type CaseEvent = Record<string, unknown>;

function displayValue(value: unknown): string | undefined {
  return typeof value === 'string' || typeof value === 'number' ? String(value) : undefined;
}

function eventTimestamp(event: CaseEvent, index: number): string {
  const value = displayValue(event['@timestamp']) ?? displayValue(event.EventTime);
  const parsed = value ? new Date(value) : null;
  if (!parsed || !Number.isFinite(parsed.getTime())) {
    throw new Error(`Evidence event ${index + 1} has no valid timestamp.`);
  }
  return `${parsed.toISOString().slice(0, 19)}Z`;
}

export function mapLocalCaseEvidence(caseId: LocalCaseId, input: unknown): InvestigationCase {
  const payload = Array.isArray(input) ? input : (input as { events?: unknown } | null)?.events;
  if (!Array.isArray(payload) || !payload.every((event) => event && typeof event === 'object')) {
    throw new Error('The evidence file must contain an event array.');
  }

  const evidence = (payload as CaseEvent[]).map((event, index) => {
    const category = displayValue(event.Category);
    const eventId = displayValue(event.EventID);
    const source = [displayValue(event.SourceName), displayValue(event.Channel)]
      .filter(Boolean)
      .join(' / ');
    return {
      id: displayValue(event.EvidenceID) || `E${String(index + 1).padStart(3, '0')}`,
      title: category || `Windows event ${eventId || index + 1}`,
      kind: 'Endpoint' as const,
      timestamp: eventTimestamp(event, index),
      source: source || 'Windows event log',
      content: JSON.stringify(event, null, 2),
      indicators: [],
    };
  });
  const caseInfo = LOCAL_CASES[caseId];

  return validateCase({
    id: caseId,
    version: 'local-archive-v1',
    title: caseInfo.title,
    category: caseInfo.category,
    provenance: 'local-archive',
    summary: `${evidence.length} events loaded from a local ${caseId.replace('_', ' ')} archive.`,
    evidence,
    advice: createLocalAdvice(evidence),
    automatedAssessment: {
      classification: 'undetermined',
      rationale: 'No automated assessment is included in this local archive view.',
      evidenceIds: [],
      limitations: [
        'Suggestions use browser-local rules; no model was run and archive data is not uploaded.',
      ],
    },
  });
}

export async function loadLocalCaseArchive(
  caseId: LocalCaseId,
  file: File,
  password: string,
): Promise<InvestigationCase> {
  if (!file.name.toLowerCase().endsWith('.7z')) {
    throw new Error('Select a .7z evidence archive.');
  }
  const worker = new Worker(new URL('./case-archive.worker.ts', import.meta.url), {
    type: 'module',
  });
  const archiveData = await file.arrayBuffer();
  try {
    const extracted = await new Promise<ArrayBuffer>((resolve, reject) => {
      worker.onmessage = (event: MessageEvent<{ data?: ArrayBuffer; error?: string }>) => {
        if (event.data.error) reject(new Error(event.data.error));
        else if (event.data.data) resolve(event.data.data);
        else reject(new Error('The evidence file was empty.'));
      };
      worker.onerror = () => reject(new Error('The local 7-Zip worker failed.'));
      worker.postMessage(
        { archive: archiveData, password, evidenceFile: LOCAL_CASES[caseId].evidenceFile },
        [archiveData],
      );
    });
    return mapLocalCaseEvidence(caseId, JSON.parse(new TextDecoder().decode(extracted)));
  } catch (error) {
    const detail = error instanceof Error ? error.message : 'Unknown archive error.';
    throw new Error(
      `Could not read ${caseId.replace('_', ' ')} evidence. Check the archive and password. ${detail}`,
    );
  } finally {
    worker.terminate();
  }
}
