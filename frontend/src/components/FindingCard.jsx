import {
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  CheckCircle2,
  HelpCircle,
  MessageSquare,
  Quote,
} from 'lucide-react';
import { PRIORITY_LABELS, PRIORITY_SHORT } from '../utils/constants';

const TYPE_LABELS = {
  confirmed: 'Confirmed',
  unclear: 'Unclear',
  missing: 'Missing',
};

export default function FindingCard({ finding, type, expanded, onToggle }) {
  const cardId = `finding-${type}-${finding.id || finding.title}`;
  const bodyId = `${cardId}-body`;
  const priority = ['high', 'medium', 'low'].includes(finding.priority)
    ? finding.priority
    : 'medium';

  return (
    <article className={`finding-card finding-${type} ${expanded ? 'is-expanded' : ''}`}>
      <button
        type="button"
        className="finding-head"
        onClick={onToggle}
        aria-expanded={expanded}
        aria-controls={bodyId}
      >
        <span className="finding-head-main">
          <span className={`badge badge-${type}`}>{TYPE_LABELS[type]}</span>
          <span className="finding-title">{finding.title || 'Untitled finding'}</span>
        </span>
        <span className="finding-head-meta">
          {type === 'missing' ? (
            <span className={`badge badge-priority-${priority}`}>
              {PRIORITY_SHORT[priority]}
            </span>
          ) : null}
          {finding.category ? (
            <span className="badge badge-category">{finding.category.replace(/_/g, ' ')}</span>
          ) : null}
          {type !== 'missing' ? (
            finding.evidence_status === 'verified' ? (
              <span className="badge badge-verified">
                <CheckCircle2 size={12} aria-hidden="true" />
                Quote verified
              </span>
            ) : (
              <span className="badge badge-unverified">Quote unavailable</span>
            )
          ) : null}
          <span className="chevron" aria-hidden="true">
            {expanded ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
          </span>
        </span>
      </button>

      {expanded ? (
        <div className="finding-body" id={bodyId}>
          {finding.description ? (
            <p className="finding-description">{finding.description}</p>
          ) : null}

          {type === 'confirmed' ? (
            <div className="evidence-block">
              <div className="evidence-label">
                <Quote size={14} aria-hidden="true" />
                <span>Exact wording from the client request</span>
              </div>
              <blockquote className="evidence-quote">
                {finding.source_quote || 'No quotation was supplied for this item.'}
              </blockquote>
              {finding.evidence_status !== 'verified' ? (
                <p className="evidence-warning">
                  <AlertTriangle size={14} aria-hidden="true" />
                  This quotation could not be verified in the original request.
                </p>
              ) : (
                <p className="evidence-caption">Verified against the original request.</p>
              )}
            </div>
          ) : null}

          {type === 'unclear' ? (
            <>
              <div className="detail-row">
                <h4 className="detail-label">
                  <AlertTriangle size={14} aria-hidden="true" />
                  Why it is unclear
                </h4>
                <p className="detail-text">{finding.reason || 'The client did not give enough detail.'}</p>
              </div>
              <div className="evidence-block">
                <div className="evidence-label">
                  <Quote size={14} aria-hidden="true" />
                  <span>Exact wording from the client request</span>
                </div>
                {finding.source_quote ? (
                  <blockquote className="evidence-quote">{finding.source_quote}</blockquote>
                ) : (
                  <p className="evidence-missing">
                    No verified quotation is available for this item.
                  </p>
                )}
                {finding.source_quote && finding.evidence_status !== 'verified' ? (
                  <p className="evidence-warning">
                    <AlertTriangle size={14} aria-hidden="true" />
                    This quotation could not be verified in the original request.
                  </p>
                ) : null}
              </div>
              {finding.suggested_question ? (
                <div className="suggested-block">
                  <h4 className="detail-label">
                    <MessageSquare size={14} aria-hidden="true" />
                    Suggested clarification
                  </h4>
                  <p className="suggested-text">{finding.suggested_question}</p>
                </div>
              ) : null}
            </>
          ) : null}

          {type === 'missing' ? (
            <>
              <div className="detail-row">
                <h4 className="detail-label">
                  <HelpCircle size={14} aria-hidden="true" />
                  Why it is missing
                </h4>
                <p className="detail-text">
                  {finding.reason || 'The client did not provide this detail.'}
                </p>
              </div>
              {finding.impact ? (
                <div className="detail-row">
                  <h4 className="detail-label">Why it matters</h4>
                  <p className="detail-text">{finding.impact}</p>
                </div>
              ) : null}
              <div className="evidence-block evidence-missing-block">
                <div className="evidence-label">
                  <Quote size={14} aria-hidden="true" />
                  <span>Evidence</span>
                </div>
                <p className="evidence-missing">
                  No supporting information was provided by the client. This detail was not
                  supplied in the original request.
                </p>
              </div>
              {finding.suggested_question ? (
                <div className="suggested-block">
                  <h4 className="detail-label">
                    <MessageSquare size={14} aria-hidden="true" />
                    Suggested question
                  </h4>
                  <p className="suggested-text">{finding.suggested_question}</p>
                </div>
              ) : null}
              <p className="finding-footer-note">
                Priority: {PRIORITY_LABELS[priority] || 'Medium priority'}
              </p>
            </>
          ) : null}
        </div>
      ) : null}
    </article>
  );
}
