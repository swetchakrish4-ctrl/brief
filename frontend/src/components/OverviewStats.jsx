import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  HelpCircle,
  ListChecks,
  MessageSquare,
  Quote,
  Search,
} from 'lucide-react';

export default function OverviewStats({ analysis, questionsCount, checklistCount }) {
  const confirmed = analysis.confirmed?.length || 0;
  const unclear = analysis.unclear?.length || 0;
  const missing = analysis.missing?.length || 0;
  const vague = analysis.vague_phrases?.length || 0;
  const contradictions = analysis.potential_contradictions?.length || 0;
  const dependencies = analysis.dependencies?.length || 0;
  const needsClarification = unclear > 0 || missing > 0 || contradictions > 0;

  const primary = [
    {
      key: 'confirmed',
      label: 'Confirmed requirements',
      value: confirmed,
      icon: CheckCircle2,
      tone: 'success',
    },
    {
      key: 'unclear',
      label: 'Unclear requirements',
      value: unclear,
      icon: AlertTriangle,
      tone: 'warning',
    },
    {
      key: 'missing',
      label: 'Missing information',
      value: missing,
      icon: HelpCircle,
      tone: 'danger',
    },
    {
      key: 'questions',
      label: 'Client questions',
      value: questionsCount,
      icon: MessageSquare,
      tone: 'accent',
    },
  ];

  const secondary = [
    { label: 'Vague phrases', value: vague, icon: Quote },
    { label: 'Potential contradictions', value: contradictions, icon: AlertCircle },
    { label: 'Dependencies', value: dependencies, icon: Search },
    { label: 'Checklist tasks', value: checklistCount, icon: ListChecks },
  ];

  return (
    <section className="overview" aria-label="Analysis overview">
      <div className="stat-grid">
        {primary.map(({ key, label, value, icon: Icon, tone }) => (
          <div className={`stat-card stat-${tone}`} key={key}>
            <span className="stat-icon" aria-hidden="true">
              <Icon size={18} />
            </span>
            <div>
              <p className="stat-value">{value}</p>
              <p className="stat-label">{label}</p>
            </div>
          </div>
        ))}
      </div>

      <div className="secondary-stats">
        {secondary.map(({ label, value, icon: Icon }) => (
          <span className="secondary-stat" key={label}>
            <Icon size={14} aria-hidden="true" />
            <span>
              <strong>{value}</strong> {label}
            </span>
          </span>
        ))}
      </div>

      <div className={`clarify-banner ${needsClarification ? 'clarify-warning' : 'clarify-ok'}`}>
        {needsClarification ? (
          <AlertCircle size={17} aria-hidden="true" />
        ) : (
          <CheckCircle2 size={17} aria-hidden="true" />
        )}
        <p>
          {needsClarification
            ? 'Clarification is needed before development. Review the unclear and missing items and send the prioritised client questions.'
            : 'No blocking ambiguity was found. Review the findings and confirm the brief with your client before starting.'}
        </p>
      </div>
    </section>
  );
}
