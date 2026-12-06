import { useEffect, useRef } from 'react';
import type { InvestigationCase } from '../api/generated';
import type { InvestigationDraft, ReviewDecision } from '../state/investigation';
import { SourceLinks } from './SourceLinks';
import { Icon } from './Icons';
interface Props {
  data: InvestigationCase;
  compact?: boolean;
  connected?: boolean;
  busy?: boolean;
  draft: InvestigationDraft;
  onInspect: (id: string) => void;
  onReview: (id: string, decision: ReviewDecision, revision?: string, record?: boolean) => void;
  onShown?: (id: string) => void;
  onAdd: (id: string) => void;
}
export function AdvicePanel({
  data,
  draft,
  onInspect,
  onReview,
  onShown,
  onAdd,
  compact = false,
  connected = false,
  busy = false,
}: Props) {
  const readOnly = busy || draft.status === 'finalised';
  const panel = useRef<HTMLElement>(null);
  useEffect(() => {
    if (!panel.current || !onShown || readOnly || !globalThis.IntersectionObserver) return;
    const observer = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        const id = entry.target.getAttribute('data-advice-id');
        if (entry.isIntersecting && id) {
          onShown(id);
          observer.unobserve(entry.target);
        }
      }
    });
    panel.current.querySelectorAll('[data-advice-id]').forEach((card) => observer.observe(card));
    return () => observer.disconnect();
  }, [data.advice, onShown, readOnly]);
  return (
    <section ref={panel} className="panel advice-panel" aria-labelledby="advice-title">
      <div className="panel-heading">
        <div>
          <span className="step-number">02</span>
          <h2 id="advice-title">AI advice</h2>
        </div>
        {!compact && <Icon name="spark" size={18} />}
      </div>
      <div className="panel-body">
        {!compact && (
          <p className="panel-intro">Check each claim against its supporting records.</p>
        )}
        {data.provenance === 'local-archive' ? (
          <p className="demo-note">
            Browser-local rule suggestions, not a live AI model. Archive evidence is not uploaded.
          </p>
        ) : connected ? (
          <p className="demo-note">
            Fixed-rule advice. Save draft to keep your review choices and revision text.
          </p>
        ) : compact ? (
          <p className="demo-note">Sample AI advice</p>
        ) : (
          <div className="demo-note">
            <span className="small-dot" />
            Fixed demo advice, not a live model response.
          </div>
        )}
        {!data.advice.length && (
          <p className="empty-state">No AI advice is available for this case.</p>
        )}
        {data.advice.map((item) => {
          const review = draft.reviews[item.id];
          return (
            <article
              className="advice-card"
              key={item.id}
              aria-label={item.title}
              data-advice-id={item.id}
            >
              <h3>{item.title}</h3>
              <div className="advice-meta">
                <span className="mono">{item.id}</span>
                <span className={`badge badge-${item.classification}`}>{item.classification}</span>
              </div>
              <div className="advice-evidence">
                <p className="advice-rationale">{item.rationale}</p>
                <SourceLinks ids={item.evidenceIds} records={data.evidence} onInspect={onInspect} />
              </div>
              <div className="review-section">
                <span className="field-label">Your response</span>
                <div className="review-buttons" role="group" aria-label={`Review ${item.id}`}>
                  {(['accept', 'revise', 'reject'] as const).map((decision) => (
                    <button
                      type="button"
                      key={decision}
                      aria-pressed={review?.decision === decision}
                      disabled={readOnly}
                      className={
                        review?.decision === decision ? `review-selected review-${decision}` : ''
                      }
                      onClick={() => onReview(item.id, decision, review?.revision ?? '')}
                    >
                      {decision[0].toUpperCase() + decision.slice(1)}
                    </button>
                  ))}
                </div>
              </div>
              {!compact && review && review.decision !== 'reject' && (
                <p className="review-feedback">
                  {review.decision === 'accept'
                    ? 'Accepted. This records your response only.'
                    : 'Revise the advice below. The original is kept above.'}{' '}
                  Use Add to findings to copy text and available source IDs. Your assessment stays
                  unchanged.
                </p>
              )}
              {review?.decision === 'revise' && (
                <label className="revision-field">
                  Your revision for {item.id}
                  <textarea
                    rows={3}
                    disabled={readOnly}
                    value={review.revision}
                    onChange={(event) => onReview(item.id, 'revise', event.target.value, false)}
                    placeholder="Explain what you would change and why."
                  />
                </label>
              )}
              {review?.decision === 'reject' && (
                <p className="review-note">
                  Rejected. This advice will not be added to your findings.
                </p>
              )}
              {review && review.decision !== 'reject' && (
                <div className="add-to-findings">
                  <button
                    type="button"
                    className="text-button"
                    disabled={readOnly || (review.decision === 'revise' && !review.revision.trim())}
                    onClick={() => onAdd(item.id)}
                  >
                    Add to findings <Icon name="arrow" size={14} />
                  </button>
                  {!compact && (
                    <span>
                      Copies text and available source IDs. You can remove citations in Your
                      findings; adding them does not verify the records.
                    </span>
                  )}
                </div>
              )}
            </article>
          );
        })}
        {!compact && (
          <div className="advice-footnote">
            <Icon name="shield" size={16} />
            <p>
              Review is separate from your final decision. Accepting advice does not submit
              findings.
            </p>
          </div>
        )}
      </div>
    </section>
  );
}
