import { useMemo, useState } from 'react';
import {
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  FileText,
  HelpCircle,
  Link2,
  MessageSquare,
  Quote,
} from 'lucide-react';
import Notice from './Notice';
import OverviewStats from './OverviewStats';
import FindingCard from './FindingCard';
import { PRIORITY_SHORT } from '../utils/constants';

const FILTERS = [
  { id: 'all', label: 'All' },
  { id: 'confirmed', label: 'Confirmed' },
  { id: 'unclear', label: 'Unclear' },
  { id: 'missing', label: 'Missing' },
];

const SECTION_META = {
  confirmed: {
    title: 'Confirmed requirements',
    subtitle: 'Explicitly stated by the client. Each item shows the exact wording that supports it.',
    empty: 'No confirmed requirements were found in this request.',
  },
  unclear: {
    title: 'Unclear requirements',
    subtitle: 'Mentioned by the client but too vague or optional to become an actionable requirement.',
    empty: 'No unclear requirements were identified.',
  },
  missing: {
    title: 'Missing information',
    subtitle: 'Details the client did not supply. These items need a question before work starts.',
    empty: 'No missing information was identified.',
  },
};

function findingKey(type, finding, index) {
  return `${type}:${finding.id || `${finding.title || 'item'}-${index}`}`;
}

export default function AnalysisView({
  analysis,
  requestText,
  questionsCount,
  checklistCount,
}) {
  const [filter, setFilter] = useState('all');
  const [expanded, setExpanded] = useState(() => new Set());

  const counts = useMemo(
    () => ({
      all:
        (analysis.confirmed?.length || 0) +
        (analysis.unclear?.length || 0) +
        (analysis.missing?.length || 0),
      confirmed: analysis.confirmed?.length || 0,
      unclear: analysis.unclear?.length || 0,
      missing: analysis.missing?.length || 0,
    }),
    [analysis],
  );

  const groups = useMemo(
    () => [
      { type: 'confirmed', items: analysis.confirmed || [] },
      { type: 'unclear', items: analysis.unclear || [] },
      { type: 'missing', items: analysis.missing || [] },
    ],
    [analysis],
  );

  const visibleGroups = groups.filter((group) => filter === 'all' || filter === group.type);

  const toggleFinding = (key) => {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  };

  const expandAll = () => {
    const keys = new Set();
    for (const group of visibleGroups) {
      group.items.forEach((item, index) => keys.add(findingKey(group.type, item, index)));
    }
    setExpanded(keys);
  };

  const collapseAll = () => setExpanded(new Set());

  const meta = analysis.meta || {};
  const vaguePhrases = analysis.vague_phrases || [];
  const contradictions = analysis.potential_contradictions || [];
  const dependencies = analysis.dependencies || [];

  return (
    <div className="view-stack">
      <OverviewStats
        analysis={analysis}
        questionsCount={questionsCount}
        checklistCount={checklistCount}
      />

      {meta.warnings?.length ? (
        <Notice variant="warning" title="Evidence checks changed some AI findings">
          <ul className="notice-list">
            {meta.warnings.map((warning, index) => (
              <li key={`${warning}-${index}`}>{warning}</li>
            ))}
          </ul>
          <p className="notice-meta">
            Quotes verified: {meta.evidence_quotes_verified ?? 0} · Quotes rejected:{' '}
            {meta.evidence_quotes_rejected ?? 0}
          </p>
        </Notice>
      ) : null}

      {requestText ? (
        <details className="original-request">
          <summary>
            <span>
              <FileText size={16} aria-hidden="true" />
              View original client request
            </span>
            <ChevronDown size={16} aria-hidden="true" className="details-chevron" />
          </summary>
          <pre className="original-request-text">{requestText}</pre>
        </details>
      ) : null}

      <section className="panel" aria-labelledby="findings-heading">
        <div className="panel-head">
          <div>
            <h2 id="findings-heading" className="panel-title">
              Requirement findings
            </h2>
            <p className="panel-subtitle">
              Filter confirmed, unclear and missing items. Select a card to inspect its evidence.
            </p>
          </div>
          <div className="panel-actions">
            <button type="button" className="btn btn-ghost btn-sm" onClick={expandAll}>
              <ChevronDown size={15} aria-hidden="true" />
              Expand all
            </button>
            <button type="button" className="btn btn-ghost btn-sm" onClick={collapseAll}>
              <ChevronUp size={15} aria-hidden="true" />
              Collapse all
            </button>
          </div>
        </div>

        <div className="filter-bar" role="group" aria-label="Filter findings by classification">
          {FILTERS.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`filter-chip ${filter === item.id ? 'is-active' : ''}`}
              aria-pressed={filter === item.id}
              onClick={() => setFilter(item.id)}
            >
              {item.label}
              <span className="filter-count">{counts[item.id]}</span>
            </button>
          ))}
        </div>

        <div className="findings-groups">
          {visibleGroups.map((group) => {
            const section = SECTION_META[group.type];
            return (
              <div className="findings-group" key={group.type}>
                <div className="group-head">
                  <h3 className="group-title">
                    {section.title}
                    <span className="count-pill">{group.items.length}</span>
                  </h3>
                  <p className="group-subtitle">{section.subtitle}</p>
                </div>
                {group.items.length === 0 ? (
                  <p className="muted-empty">{section.empty}</p>
                ) : (
                  <div className="findings-list">
                    {group.items.map((item, index) => {
                      const key = findingKey(group.type, item, index);
                      return (
                        <FindingCard
                          key={key}
                          finding={item}
                          type={group.type}
                          expanded={expanded.has(key)}
                          onToggle={() => toggleFinding(key)}
                        />
                      );
                    })}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </section>

      <section className="panel" aria-labelledby="vague-heading">
        <div className="panel-head">
          <div>
            <h2 id="vague-heading" className="panel-title">
              Vague language
              <span className="count-pill">{vaguePhrases.length}</span>
            </h2>
            <p className="panel-subtitle">
              Subjective or undefined phrases found by rule-based checks and AI context analysis.
            </p>
          </div>
        </div>
        {vaguePhrases.length === 0 ? (
          <p className="muted-empty">No vague phrases were detected.</p>
        ) : (
          <div className="vague-grid">
            {vaguePhrases.map((item, index) => (
              <article className="info-card" key={item.id || `${item.phrase}-${index}`}>
                <div className="info-card-head">
                  <span className="phrase-chip">“{item.phrase}”</span>
                  <span
                    className={`badge ${
                      item.source === 'rule_based' ? 'badge-neutral' : 'badge-ai'
                    }`}
                  >
                    {item.source === 'rule_based' ? 'Rule-based' : 'AI detected'}
                  </span>
                </div>
                {item.related_requirement ? (
                  <p className="related-line">Related requirement: {item.related_requirement}</p>
                ) : null}
                <p className="info-card-text">{item.explanation}</p>
                <p className="info-card-detail">
                  <strong>Needs clarification:</strong> {item.needs_clarification}
                </p>
                {item.suggested_question ? (
                  <div className="suggested-block">
                    <h4 className="detail-label">
                      <MessageSquare size={14} aria-hidden="true" />
                      Suggested question
                    </h4>
                    <p className="suggested-text">{item.suggested_question}</p>
                  </div>
                ) : null}
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="panel" aria-labelledby="contradictions-heading">
        <div className="panel-head">
          <div>
            <h2 id="contradictions-heading" className="panel-title">
              Potential contradictions
              <span className="count-pill">{contradictions.length}</span>
            </h2>
            <p className="panel-subtitle">
              Conflicting or confusing statements that may change the scope. These are potential
              conflicts, not confirmed errors.
            </p>
          </div>
        </div>
        {contradictions.length === 0 ? (
          <p className="muted-empty">No potential contradictions were detected.</p>
        ) : (
          <div className="stack-list">
            {contradictions.map((item, index) => (
              <article
                className="info-card contradiction-card"
                key={item.id || `${item.title}-${index}`}
              >
                <div className="info-card-head">
                  <h3 className="info-card-title">
                    <AlertTriangle size={16} aria-hidden="true" />
                    {item.title}
                  </h3>
                  <span className={`badge badge-priority-${item.priority || 'high'}`}>
                    {PRIORITY_SHORT[item.priority] || 'High'}
                  </span>
                </div>
                {item.statements?.length ? (
                  <div className="statements-block">
                    <p className="detail-label">Relevant statements</p>
                    <ul className="statement-list">
                      {item.statements.map((statement, statementIndex) => (
                        <li key={`${statement}-${statementIndex}`}>
                          <Quote size={13} aria-hidden="true" />
                          <span>{statement}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                ) : null}
                <p className="info-card-text">{item.explanation}</p>
                {item.impact ? (
                  <p className="info-card-detail">
                    <strong>Impact:</strong> {item.impact}
                  </p>
                ) : null}
                {item.suggested_question ? (
                  <div className="suggested-block">
                    <h4 className="detail-label">
                      <MessageSquare size={14} aria-hidden="true" />
                      Suggested clarification
                    </h4>
                    <p className="suggested-text">{item.suggested_question}</p>
                  </div>
                ) : null}
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="panel" aria-labelledby="dependencies-heading">
        <div className="panel-head">
          <div>
            <h2 id="dependencies-heading" className="panel-title">
              Dependencies
              <span className="count-pill">{dependencies.length}</span>
            </h2>
            <p className="panel-subtitle">
              Prerequisites needed to deliver the project. Only items stated by the client are
              marked as explicit.
            </p>
          </div>
        </div>
        {dependencies.length === 0 ? (
          <p className="muted-empty">No project dependencies were identified.</p>
        ) : (
          <div className="stack-list">
            {dependencies.map((item, index) => (
              <article className="info-card dependency-card" key={item.id || `${item.name}-${index}`}>
                <div className="info-card-head">
                  <h3 className="info-card-title">
                    <Link2 size={16} aria-hidden="true" />
                    {item.name}
                  </h3>
                  <span
                    className={`badge ${
                      item.status === 'explicitly_stated'
                        ? 'badge-verified'
                        : 'badge-neutral'
                    }`}
                  >
                    {item.status === 'explicitly_stated' ? 'Explicitly stated' : 'Suggested'}
                  </span>
                </div>
                <p className="info-card-text">{item.why_needed}</p>
                <div className="meta-line">
                  {item.suggested_owner ? (
                    <span>Suggested owner: {item.suggested_owner}</span>
                  ) : null}
                  {item.related_requirement ? (
                    <span>Related requirement: {item.related_requirement}</span>
                  ) : null}
                </div>
                {item.source_quote ? (
                  <div className="evidence-block">
                    <div className="evidence-label">
                      <Quote size={14} aria-hidden="true" />
                      <span>Exact wording from the client request</span>
                    </div>
                    <blockquote className="evidence-quote">{item.source_quote}</blockquote>
                  </div>
                ) : null}
              </article>
            ))}
          </div>
        )}
      </section>

      <p className="section-foot-note">
        <HelpCircle size={14} aria-hidden="true" />
        Missing items never use a source quote. They explain that the client did not supply the
        detail.
      </p>
    </div>
  );
}
