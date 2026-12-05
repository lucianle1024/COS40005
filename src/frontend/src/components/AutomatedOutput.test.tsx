import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { loadDemoCase } from '../api/demo-provider';
import { AutomatedOutput } from './AutomatedOutput';

describe('Condition B automated output', () => {
  it('renders the configured provider report with inspectable sources', async () => {
    const data = await loadDemoCase('case-01');
    data.conditionBReport = {
      model: 'nvidia/nemotron-3-ultra-550b-a55b:free',
      promptVersion: 'condition-b-v4',
      runDurationMs: 13292,
      summary: 'A synthetic connection attempt was recorded.',
      reportedIocs: [
        {
          type: 'sha1',
          value: 'a'.repeat(40),
          evidenceIds: ['E01'],
          confidence: 'Medium',
        },
      ],
      timeline: [
        {
          timestamp: 'Time of event',
          description: 'Synthetic connection attempt',
          evidenceIds: ['E01'],
        },
      ],
      recommendedActions: ['Review related records.'],
    };
    const onInspect = vi.fn();

    render(<AutomatedOutput data={data} connected onInspect={onInspect} />);

    expect(
      screen.getByText(
        /Configured AI-only analysis from nvidia\/nemotron-3-ultra-550b-a55b:free.*13\.3 seconds/,
      ),
    ).toBeVisible();
    expect(screen.getByText(/sha1:/)).toBeVisible();
    expect(screen.getByText('Time of event')).toBeVisible();
    expect(screen.getByText('Review related records.')).toBeVisible();
    fireEvent.click(screen.getAllByRole('button', { name: 'Inspect source E01' })[0]);
    expect(onInspect).toHaveBeenCalledWith('E01');
  });
});
