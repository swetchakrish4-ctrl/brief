import { useState } from 'react';
import {
  Copy,
  Loader2,
  MessageSquare,
  Plus,
  Sparkles,
  Trash2,
} from 'lucide-react';
import AutoTextarea from './AutoTextarea';
import EmptyState from './EmptyState';
import ErrorBanner from './ErrorBanner';
import Modal from './Modal';
import {
  PRIORITY_LABELS,
  PRIORITY_ORDER,
  PRIORITY_SHORT,
} from '../utils/constants';
import { buildQuestionsText, copyText } from '../utils/export';
import { createLocalId, groupQuestions } from '../utils/normalize';

export default function QuestionsView({
  questions,
  projectTitle,
  onChange,
  onGenerate,
  generating,
  error,
  onNotify,
}) {
  const [message, setMessage] = useState(null);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const list = Array.isArray(questions) ? questions : [];
  const groups = groupQuestions(list);

  const updateItem = (id, patch) => {
    onChange(list.map((item) => (item.id === id ? { ...item, ...patch } : item)));
  };

  const removeItem = (id) => {
    onChange(list.filter((item) => item.id !== id));
  };

  const addQuestion = () => {
    const id = createLocalId('question');
    onChange([
      ...list,
      {
        id,
        question: '',
        reason: '',
        priority: 'medium',
        related_requirement: '',
        related_finding_id: null,
      },
    ]);
    window.setTimeout(() => {
      const el = document.getElementById(`question-input-${id}`);
      if (el) {
        el.focus();
        el.scrollIntoView({ block: 'center', behavior: 'smooth' });
      }
    }, 60);
  };

  const handleGenerateClick = async () => {
    if (generating) return;
    if (list.length > 0) {
      setConfirmOpen(true);
      return;
    }
    await onGenerate();
  };

  const confirmRegenerate = async () => {
    setConfirmOpen(false);
    await onGenerate();
  };

  const copyOne = async (item) => {
    try {
      if (!item.question?.trim()) throw new Error('This question is still empty.');
      await copyText(item.question.trim());
      onNotify?.('Question copied to clipboard.', 'success');
    } catch (copyError) {
      onNotify?.(copyError?.message || 'Copy failed. Please try again.', 'error');
    }
  };

  const copyAll = async () => {
    try {
      await copyText(buildQuestionsText(list, { grouped: false, projectTitle }));
      onNotify?.('All questions copied to clipboard.', 'success');
    } catch (copyError) {
      onNotify?.(copyError?.message || 'Copy failed. Please try again.', 'error');
    }
  };

  const copyByPriority = async () => {
    try {
      await copyText(buildQuestionsText(list, { grouped: true, projectTitle }));
      onNotify?.('Questions grouped by priority copied to clipboard.', 'success');
    } catch (copyError) {
      onNotify?.(copyError?.message || 'Copy failed. Please try again.', 'error');
    }
  };

  const copyGroup = async (priority) => {
    try {
      await copyText(buildQuestionsText(groups[priority], { grouped: true, projectTitle }));
      onNotify?.(`${PRIORITY_LABELS[priority]} questions copied to clipboard.`, 'success');
    } catch (copyError) {
      onNotify?.(copyError?.message || 'Copy failed. Please try again.', 'error');
    }
  };

  const formatMessage = () => {
    const rank = (q) => PRIORITY_ORDER.indexOf(q.priority);
    const lines = [...list].filter((q) => q.question.trim()).sort((a, b) => rank(a) - rank(b))
      .map((q, n) => `${n + 1}. ${q.question.trim()}`);
    return `Hi!\n\nThank you for the details. Before I start, could you help me with these?\n\n${lines.join('\n')}\n\nThank you!`;
  };

  const copyMessage = async () => {
    try {
      await copyText(message);
      onNotify?.('Message copied.', 'success');
    } catch {
      onNotify?.('Could not copy the message.');
    }
  };

  return (
    <div className="view-stack">
      {message !== null ? (
        <div className="follow-up">
          <label htmlFor="client-message">Ready-to-send message (edit before sending)</label>
          <textarea id="client-message" rows={10} value={message} onChange={(e) => setMessage(e.target.value)} />
          <button type="button" className="btn btn-secondary btn-sm" onClick={copyMessage}>Copy</button>
          <a className="btn btn-secondary btn-sm" target="_blank" rel="noreferrer" href={`https://wa.me/?text=${encodeURIComponent(message)}`}>Open in WhatsApp</a>
          <a className="btn btn-secondary btn-sm" href={`mailto:?subject=${encodeURIComponent('A few questions about your project')}&body=${encodeURIComponent(message)}`}>Open in email</a>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => setMessage(null)}>Close</button>
        </div>
      ) : null}
      <div className="view-toolbar">
        <div>
          <h2 className="view-title">Client questions</h2>
          <p className="view-subtitle">
            Clarifications grouped by priority. Edit, add or copy questions to send to your
            client. Changes are saved in this tab.
          </p>
        </div>
        <div className="view-actions">
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={copyAll}
            disabled={!list.length}
          >
            <Copy size={15} aria-hidden="true" />
            Copy all questions
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={copyByPriority}
            disabled={!list.length}
          >
            <Copy size={15} aria-hidden="true" />
            Copy by priority
          </button>
          <button type="button" className="btn btn-secondary btn-sm" disabled={!list.length} onClick={() => setMessage(formatMessage())}>
            Format for WhatsApp / Email
          </button>
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={handleGenerateClick}
            disabled={generating}
          >
            {generating ? (
              <Loader2 size={15} className="spin" aria-hidden="true" />
            ) : list.length ? (
              <Sparkles size={15} aria-hidden="true" />
            ) : (
              <Plus size={15} aria-hidden="true" />
            )}
            {generating
              ? 'Generating questions…'
              : list.length
                ? 'Regenerate questions'
                : 'Generate questions'}
          </button>
        </div>
      </div>

      {error ? <ErrorBanner message={error.message} onRetry={error.retry} /> : null}

      {generating ? (
        <p className="loading-hint" role="status" aria-live="polite">
          Grouping questions by priority. This can take a few seconds.
        </p>
      ) : null}

      {list.length === 0 ? (
        <div className="panel">
          <EmptyState
            icon={MessageSquare}
            title="No client questions yet"
            description="Generate prioritised questions from the analysis, or add your own."
            action={
              <div className="empty-action-row">
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={handleGenerateClick}
                  disabled={generating}
                >
                  {generating ? (
                    <Loader2 size={16} className="spin" aria-hidden="true" />
                  ) : (
                    <Sparkles size={16} aria-hidden="true" />
                  )}
                  {generating ? 'Generating questions…' : 'Generate questions'}
                </button>
                <button type="button" className="btn btn-secondary" onClick={addQuestion}>
                  <Plus size={15} aria-hidden="true" />
                  Add question
                </button>
              </div>
            }
          />
        </div>
      ) : (
        <>
          <div className="question-groups">
            {PRIORITY_ORDER.map((priority) => {
              const group = groups[priority];
              return (
                <section
                  className="question-group"
                  key={priority}
                  aria-labelledby={`questions-${priority}-heading`}
                >
                  <div className="group-head question-group-head">
                    <h3 id={`questions-${priority}-heading`} className="group-title">
                      <span
                        className={`priority-dot priority-dot-${priority}`}
                        aria-hidden="true"
                      />
                      {PRIORITY_LABELS[priority]}
                      <span className="count-pill">{group.length}</span>
                    </h3>
                    {group.length > 0 ? (
                      <button
                        type="button"
                        className="btn btn-ghost btn-sm"
                        onClick={() => copyGroup(priority)}
                      >
                        <Copy size={14} aria-hidden="true" />
                        Copy group
                      </button>
                    ) : null}
                  </div>

                  {group.length === 0 ? (
                    <p className="muted-empty">
                      No {PRIORITY_SHORT[priority].toLowerCase()} priority questions.
                    </p>
                  ) : (
                    <div className="stack-list">
                      {group.map((item) => {
                        const number = list.findIndex((entry) => entry.id === item.id) + 1;
                        return (
                          <article className="panel question-card" key={item.id}>
                            <div className="question-top">
                              <span className="question-number" aria-hidden="true">
                                Q{number}
                              </span>
                              <AutoTextarea
                                id={`question-input-${item.id}`}
                                value={item.question || ''}
                                onChange={(event) =>
                                  updateItem(item.id, { question: event.target.value })
                                }
                                placeholder="Type the question to ask your client…"
                                aria-label={`Question ${number} text`}
                                className="question-input"
                              />
                              <div className="question-actions">
                                <button
                                  type="button"
                                  className="icon-btn"
                                  onClick={() => copyOne(item)}
                                  aria-label={`Copy question ${number}`}
                                  title="Copy question"
                                >
                                  <Copy size={16} aria-hidden="true" />
                                </button>
                                <button
                                  type="button"
                                  className="icon-btn icon-btn-danger"
                                  onClick={() => removeItem(item.id)}
                                  aria-label={`Delete question ${number}`}
                                  title="Delete question"
                                >
                                  <Trash2 size={16} aria-hidden="true" />
                                </button>
                              </div>
                            </div>

                            <div className="question-fields">
                              <label className="mini-field">
                                <span>Priority</span>
                                <select
                                  className="select-input"
                                  value={item.priority}
                                  onChange={(event) =>
                                    updateItem(item.id, { priority: event.target.value })
                                  }
                                >
                                  {PRIORITY_ORDER.map((value) => (
                                    <option key={value} value={value}>
                                      {PRIORITY_LABELS[value]}
                                    </option>
                                  ))}
                                </select>
                              </label>
                              <label className="mini-field mini-field-wide">
                                <span>Related requirement (optional)</span>
                                <input
                                  type="text"
                                  className="text-input"
                                  value={item.related_requirement || ''}
                                  onChange={(event) =>
                                    updateItem(item.id, {
                                      related_requirement: event.target.value,
                                    })
                                  }
                                  placeholder="Which requirement or topic does this question relate to?"
                                />
                              </label>
                            </div>

                            <div className="field field-full question-reason">
                              <label
                                htmlFor={`question-reason-${item.id}`}
                                className="field-label"
                              >
                                Why this question matters
                              </label>
                              <AutoTextarea
                                id={`question-reason-${item.id}`}
                                value={item.reason || ''}
                                onChange={(event) =>
                                  updateItem(item.id, { reason: event.target.value })
                                }
                                placeholder="Explain why the answer changes the scope, cost or timeline"
                              />
                            </div>
                          </article>
                        );
                      })}
                    </div>
                  )}
                </section>
              );
            })}
          </div>

          <div>
            <button type="button" className="btn btn-ghost add-item-btn" onClick={addQuestion}>
              <Plus size={15} aria-hidden="true" />
              Add question
            </button>
          </div>
        </>
      )}

      <Modal
        open={confirmOpen}
        title="Replace current questions?"
        description="BriefReady will generate a new set of questions from the analysis. Your current questions and edits will be replaced."
        confirmLabel="Replace questions"
        cancelLabel="Keep current questions"
        onConfirm={confirmRegenerate}
        onCancel={() => setConfirmOpen(false)}
        danger
      />
    </div>
  );
}
