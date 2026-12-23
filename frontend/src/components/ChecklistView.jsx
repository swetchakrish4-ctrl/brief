import { CheckCircle2, Copy, ListChecks, Plus, Trash2 } from 'lucide-react';
import AutoTextarea from './AutoTextarea';
import EmptyState from './EmptyState';
import {
  CHECKLIST_SOURCE_LABELS,
  CHECKLIST_STATUSES,
  CHECKLIST_STATUS_LABELS,
} from '../utils/constants';
import { buildChecklistText, copyText } from '../utils/export';
import { createLocalId } from '../utils/normalize';

const SOURCE_OPTIONS = ['confirmed', 'to_be_confirmed', 'suggested'];

export default function ChecklistView({ checklist, projectTitle, onChange, onNotify }) {
  const list = Array.isArray(checklist) ? checklist : [];
  const total = list.length;
  const completed = list.filter((item) => item.status === 'completed').length;
  const inProgress = list.filter((item) => item.status === 'in_progress').length;
  const notStarted = total - completed - inProgress;
  const percent = total ? Math.round((completed / total) * 100) : 0;

  const updateItem = (id, patch) => {
    onChange(list.map((item) => (item.id === id ? { ...item, ...patch } : item)));
  };

  const removeItem = (id) => {
    onChange(list.filter((item) => item.id !== id));
  };

  const toggleComplete = (id) => {
    const item = list.find((entry) => entry.id === id);
    if (!item) return;
    updateItem(id, { status: item.status === 'completed' ? 'not_started' : 'completed' });
  };

  const addTask = () => {
    const id = createLocalId('task');
    onChange([
      ...list,
      {
        id,
        task: '',
        description: '',
        status: 'not_started',
        source_classification: 'suggested',
        related_finding_id: null,
        notes: '',
      },
    ]);
    window.setTimeout(() => {
      const el = document.getElementById(`task-input-${id}`);
      if (el) {
        el.focus();
        el.scrollIntoView({ block: 'center', behavior: 'smooth' });
      }
    }, 60);
  };

  const handleCopy = async () => {
    try {
      await copyText(buildChecklistText(list, projectTitle));
      onNotify?.('Checklist copied to clipboard.', 'success');
    } catch (error) {
      onNotify?.(error?.message || 'Copy failed. Please try again.', 'error');
    }
  };

  return (
    <div className="view-stack">
      <div className="view-toolbar">
        <div>
          <h2 className="view-title">Deliverables checklist</h2>
          <p className="view-subtitle">
            Track the work derived from confirmed requirements. Unconfirmed items stay as
            confirmation tasks. Every task, label and note is editable.
          </p>
        </div>
        <div className="view-actions">
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={handleCopy}
            disabled={!list.length}
          >
            <Copy size={15} aria-hidden="true" />
            Copy checklist
          </button>
          <button type="button" className="btn btn-primary btn-sm" onClick={addTask}>
            <Plus size={15} aria-hidden="true" />
            Add task
          </button>
        </div>
      </div>

      <section className="panel checklist-summary" aria-label="Checklist progress">
        <div className="progress-head">
          <div className="progress-stats">
            <span>
              <strong>{total}</strong> Total
            </span>
            <span>
              <strong>{completed}</strong> Completed
            </span>
            <span>
              <strong>{inProgress}</strong> In progress
            </span>
            <span>
              <strong>{notStarted}</strong> Not started
            </span>
          </div>
          <span className="progress-percent">{percent}% complete</span>
        </div>
        <div
          className="progress-track"
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={total || 1}
          aria-valuenow={completed}
          aria-label="Checklist progress"
        >
          <div className="progress-fill" style={{ width: `${percent}%` }} />
        </div>
      </section>

      {list.length === 0 ? (
        <div className="panel">
          <EmptyState
            icon={ListChecks}
            title="No checklist tasks yet"
            description="Add a task, or generate the project brief to derive tasks from confirmed requirements."
            action={
              <button type="button" className="btn btn-primary" onClick={addTask}>
                <Plus size={15} aria-hidden="true" />
                Add task
              </button>
            }
          />
        </div>
      ) : (
        <div className="stack-list">
          {list.map((item, index) => {
            const isComplete = item.status === 'completed';
            const taskLabel = item.task || 'Untitled task';
            return (
              <article
                key={item.id}
                className={`panel checklist-card ${isComplete ? 'is-complete' : ''}`}
              >
                <div className="checklist-card-top">
                  <input
                    type="checkbox"
                    className="task-checkbox"
                    checked={isComplete}
                    onChange={() => toggleComplete(item.id)}
                    aria-label={
                      isComplete
                        ? `Mark "${taskLabel}" as not complete`
                        : `Mark "${taskLabel}" as complete`
                    }
                  />
                  <input
                    id={`task-input-${item.id}`}
                    type="text"
                    className={`text-input task-input ${isComplete ? 'task-done-text' : ''}`}
                    value={item.task}
                    onChange={(event) => updateItem(item.id, { task: event.target.value })}
                    placeholder="Task name"
                    aria-label={`Task ${index + 1} name`}
                  />
                  <button
                    type="button"
                    className="icon-btn icon-btn-danger"
                    onClick={() => removeItem(item.id)}
                    aria-label={`Delete task ${index + 1}: ${taskLabel}`}
                    title="Delete task"
                  >
                    <Trash2 size={16} aria-hidden="true" />
                  </button>
                </div>
                <div className="checklist-card-body">
                  <AutoTextarea
                    value={item.description || ''}
                    onChange={(event) =>
                      updateItem(item.id, { description: event.target.value })
                    }
                    placeholder="Description (optional)"
                    aria-label={`Task ${index + 1} description`}
                  />
                  <div className="task-meta-grid">
                    <label className="mini-field">
                      <span>Status</span>
                      <select
                        className="select-input"
                        value={item.status}
                        onChange={(event) => updateItem(item.id, { status: event.target.value })}
                      >
                        {CHECKLIST_STATUSES.map((status) => (
                          <option key={status} value={status}>
                            {CHECKLIST_STATUS_LABELS[status]}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label className="mini-field">
                      <span>Source classification</span>
                      <select
                        className="select-input"
                        value={item.source_classification}
                        onChange={(event) =>
                          updateItem(item.id, { source_classification: event.target.value })
                        }
                      >
                        {SOURCE_OPTIONS.map((source) => (
                          <option key={source} value={source}>
                            {CHECKLIST_SOURCE_LABELS[source]}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label className="mini-field mini-field-wide">
                      <span>Notes</span>
                      <input
                        type="text"
                        className="text-input"
                        value={item.notes || ''}
                        onChange={(event) => updateItem(item.id, { notes: event.target.value })}
                        placeholder="Optional notes, blockers or client answers"
                      />
                    </label>
                  </div>
                </div>
              </article>
            );
          })}
          <div>
            <button type="button" className="btn btn-ghost add-item-btn" onClick={addTask}>
              <Plus size={15} aria-hidden="true" />
              Add task
            </button>
          </div>
        </div>
      )}

      {list.length > 0 && completed === total ? (
        <p className="complete-note" role="status">
          <CheckCircle2 size={16} aria-hidden="true" />
          All checklist tasks are complete.
        </p>
      ) : null}
    </div>
  );
}
