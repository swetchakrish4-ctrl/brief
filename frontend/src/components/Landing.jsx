import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Eraser,
  FileText,
  ListChecks,
  Loader2,
  Quote,
  ShieldCheck,
  Sparkles,
  Wand2,
} from 'lucide-react';
import {
  MAX_REQUEST_CHARS,
  PLACEHOLDER_REQUEST,
  PRIVACY_NOTICE_INPUT,
} from '../utils/constants';
import ErrorBanner from './ErrorBanner';
import { parseThread } from '../utils/thread';

const FEATURES = [
  {
    icon: CheckCircle2,
    title: 'Confirmed, unclear and missing',
    text: 'See what the client explicitly asked for, what is too vague to build, and which details are still missing.',
  },
  {
    icon: Quote,
    title: 'Evidence for every finding',
    text: 'Confirmed and unclear items show the exact wording from the client message so you can verify each interpretation.',
  },
  {
    icon: ListChecks,
    title: 'Brief, checklist and questions',
    text: 'Generate an editable project brief, a deliverables checklist and prioritised client questions ready to send.',
  },
];

const STEPS = [
  {
    number: '01',
    title: 'Paste the client message',
    text: 'Use the original email, chat message or notes. Line breaks and wording are preserved.',
  },
  {
    number: '02',
    title: 'Review the analysis',
    text: 'Check confirmed requirements, unclear expectations, missing information, vague language and dependencies.',
  },
  {
    number: '03',
    title: 'Generate and export',
    text: 'Create the project brief and checklist, edit anything, then copy or download the results.',
  },
];

export default function Landing({
  requestText,
  onRequestTextChange,
  onClear,
  onTrySample,
  onAnalyze,
  loading,
  inputError,
  actionError,
  clientName,
  onClientChange,
}) {
  const senders = [...new Set(parseThread(requestText).map((m) => m.sender))]
    .filter((name) => name !== 'Original message');
  const trimmedLength = requestText.trim().length;
  const overLimit = trimmedLength > MAX_REQUEST_CHARS;

  const handleSubmit = (event) => {
    event.preventDefault();
    if (loading) return;
    onAnalyze();
  };

  return (
    <main id="main-content" className="landing">
      <section className="hero">
        <div className="container hero-inner">
          <span className="eyebrow">
            <Sparkles size={14} aria-hidden="true" />
            AI requirement analysis for freelancers and teams
          </span>
          <h1 className="hero-title">
            Turn vague project requests into clear project briefs.
          </h1>
          <p className="hero-subtitle">
            Paste a client&apos;s message. BriefReady identifies confirmed requirements,
            unclear expectations and missing information before you begin.
          </p>

          <form className="request-card" onSubmit={handleSubmit} noValidate>
            <div className="field-head">
              <label htmlFor="request-input" className="field-label">
                Original client request
              </label>
              <span
                id="char-count"
                className={`char-count ${overLimit ? 'char-count-over' : ''}`}
                aria-live="polite"
              >
                {requestText.length.toLocaleString('en-US')} /{' '}
                {MAX_REQUEST_CHARS.toLocaleString('en-US')}
              </span>
            </div>

            <textarea
              id="request-input"
              className={`request-textarea ${inputError ? 'input-invalid' : ''}`}
              placeholder={PLACEHOLDER_REQUEST}
              value={requestText}
              onChange={(event) => onRequestTextChange(event.target.value)}
              aria-describedby={`char-count${inputError ? ' input-error' : ''}`}
              aria-invalid={inputError ? 'true' : 'false'}
              disabled={loading}
              spellCheck="true"
            />

            {senders.length > 1 ? (
              <div className="client-picker">
                <label htmlFor="client-name">Who is the client?</label>
                <select id="client-name" value={senders.includes(clientName) ? clientName : ''}
                  onChange={(event) => onClientChange(event.target.value)} disabled={loading}>
                  <option value="">Not sure</option>
                  {senders.map((name) => <option key={name} value={name}>{name}</option>)}
                </select>
                <small>Other people’s suggestions won’t count unless the client agrees.</small>
              </div>
            ) : null}

            {inputError ? (
              <p id="input-error" className="input-error" role="alert">
                <AlertCircle size={15} aria-hidden="true" />
                <span>{inputError}</span>
              </p>
            ) : overLimit ? (
              <p className="input-error" role="alert">
                <AlertCircle size={15} aria-hidden="true" />
                <span>
                  The request is over the limit by{' '}
                  {(trimmedLength - MAX_REQUEST_CHARS).toLocaleString('en-US')} characters.
                </span>
              </p>
            ) : null}

            <div className="request-toolbar">
              <div className="request-toolbar-left">
                <button
                  type="button"
                  className="btn btn-ghost"
                  onClick={onClear}
                  disabled={loading || !requestText}
                >
                  <Eraser size={15} aria-hidden="true" />
                  Clear
                </button>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={onTrySample}
                  disabled={loading}
                >
                  <FileText size={15} aria-hidden="true" />
                  Try Sample
                </button>
              </div>
              <button type="submit" className="btn btn-primary" disabled={loading}>
                {loading ? (
                  <Loader2 size={16} className="spin" aria-hidden="true" />
                ) : (
                  <Wand2 size={16} aria-hidden="true" />
                )}
                {loading ? 'Analysing request…' : 'Analyse Request'}
                {!loading ? <ArrowRight size={16} aria-hidden="true" /> : null}
              </button>
            </div>

            {loading ? (
              <p className="loading-hint" role="status" aria-live="polite">
                Reading the request, checking requirements and preparing findings…
              </p>
            ) : null}

            {actionError ? (
              <div className="request-error">
                <ErrorBanner message={actionError} onRetry={onAnalyze} retryLabel="Retry analysis" />
                <p className="error-keep-note">
                  Your original request is still here. Nothing was replaced.
                </p>
              </div>
            ) : null}

            <p className="privacy-inline">
              <ShieldCheck size={15} aria-hidden="true" />
              <span>{PRIVACY_NOTICE_INPUT}</span>
            </p>
          </form>
        </div>
      </section>

      <section className="landing-section" id="how-it-works" aria-labelledby="how-title">
        <div className="container">
          <div className="section-heading">
            <h2 id="how-title">How BriefReady works</h2>
            <p>Three steps from an informal message to a structured, editable project brief.</p>
          </div>
          <ol className="steps-grid">
            {STEPS.map((step) => (
              <li key={step.number} className="step-card">
                <span className="step-number">{step.number}</span>
                <h3>{step.title}</h3>
                <p>{step.text}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="landing-section landing-section-alt" aria-labelledby="features-title">
        <div className="container">
          <div className="section-heading">
            <h2 id="features-title">Built for clarity and traceability</h2>
            <p>BriefReady separates what is confirmed from what still needs a client decision.</p>
          </div>
          <div className="features-grid">
            {FEATURES.map(({ icon: Icon, title, text }) => (
              <article key={title} className="feature-card">
                <span className="feature-icon" aria-hidden="true">
                  <Icon size={19} />
                </span>
                <h3>{title}</h3>
                <p>{text}</p>
              </article>
            ))}
          </div>
        </div>
      </section>
    </main>
  );
}
