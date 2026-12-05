import type { AdviceItem, EvidenceRecord } from './generated';

type Rule = {
  id: string;
  title: string;
  classification: AdviceItem['classification'];
  rationale: string;
  match: RegExp;
};

const rules: Rule[] = [
  {
    id: 'local-powershell',
    title: 'Review PowerShell activity',
    classification: 'suspicious',
    rationale:
      'PowerShell activity appears in the supplied records. Check the command, parent process, user, and approved change context before deciding whether it was expected.',
    match: /powershell|\b410[34]\b/i,
  },
  {
    id: 'local-credentials',
    title: 'Review explicit credential use',
    classification: 'undetermined',
    rationale:
      'A record may describe explicit credential use. Confirm which account and process were involved, and whether the activity matches an approved administrative task.',
    match: /\b4648\b|explicit credential|runas(?:\.exe)?/i,
  },
  {
    id: 'local-configuration',
    title: 'Validate system configuration changes',
    classification: 'undetermined',
    rationale:
      'The records include system or registry configuration activity. Compare the changes with the approved provisioning plan and verify the resulting settings.',
    match: /winlogon|autologon|offlinejoin|netlogon|registry|domain join|computer.?name/i,
  },
  {
    id: 'local-network',
    title: 'Correlate network activity with processes',
    classification: 'undetermined',
    rationale:
      'Network-related activity appears in the records. Correlate its time, host, and process with nearby events before drawing a conclusion.',
    match: /\bnetwork\b|\bconnection\b|\bdns\b|destination|remote address|event.?id.{0,8}\b3\b/i,
  },
];

/** Browser-local rule suggestions for encrypted archives; evidence is never sent to a service. */
export function createLocalAdvice(evidence: EvidenceRecord[]): AdviceItem[] {
  const searchable = evidence.map((record) => ({
    record,
    text: `${record.title}\n${record.content}`,
  }));
  return rules.flatMap((rule) => {
    const evidenceIds = searchable
      .filter(({ text }) => rule.match.test(text))
      .map(({ record }) => record.id);
    return evidenceIds.length
      ? [
          {
            id: rule.id,
            title: rule.title,
            classification: rule.classification,
            rationale: rule.rationale,
            evidenceIds: evidenceIds.slice(0, 8),
          },
        ]
      : [];
  });
}
