import { useContext } from 'react';
import { ChangedSections } from '../utils/changedContext';
import { useState } from 'react';
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  FileText,
  Info,
  ListChecks,
  Loader2,
  RefreshCw,
  Sparkles,
} from 'lucide-react';
import AutoTextarea from './AutoTextarea';
import EditableTextList from './EditableTextList';
import EditableDeliverables from './EditableDeliverables';
import EditableResponsibilities from './EditableResponsibilities';
import ErrorBanner from './ErrorBanner';
import Notice from './Notice';
import { SUGGESTED_ACCEPTANCE_NOTE } from '../utils/constants';

function BriefSection({ number, title, description, children }) {
  const updated = useContext(ChangedSections).includes(title.toLowerCase());
  return (
    <section className={`panel brief-section${updated ? ' is-updated' : ''}`}>
      <div className="brief-section-head">
        <span className="section-number" aria-hidden="true">
          {number}
        </span>
        <div>
          <h3 className="brief-section-title">{title}{updated ? <mark className="updated-tag">Updated</mark> : null}</h3>
          {description ? <p className="brief-section-subtitle">{description}</p> : null}
        </div>
      </div>
      <div className="brief-section-body">{children}</div>
    </section>
  );
}

export default function BriefView({
  analysis,
  brief,
  checklist,
  generating,
  refining,
  error,
  onGenerate,
  onRefine,
  onUpdate,
  onOpenChecklist,
}) {
  const detailsUpdated = useContext(ChangedSections).some((n) => n.startsWith('project '));
  const [instructions, setInstructions] = useState('');
  const [instructionsError, setInstructionsError] = useState('');

  if (!brief) {
    return (
      <div className="view-stack">
        <section className="empty-panel">
          <span className="empty-icon" aria-hidden="true">
            <FileText size={22} />
          </span>
          <h2 className="empty-title">Generate your project brief</h2>
          <p className="empty-description">
            Turn the reviewed analysis into a structured, editable brief with scope, deliverables,
            timeline, responsibilities, assumptions and definition of done.
          </p>
          <ul className="check-list">
            <li>
              <CheckCircle2 size={16} aria-hidden="true" />
              {analysis.confirmed?.length || 0} confirmed requirements become the confirmed scope
            </li>
            <li>
              <AlertCircle size={16} aria-hidden="true" />
              {analysis.unclear?.length || 0} unclear items stay open until the client confirms
              them
            </li>
            <li>
              <FileText size={16} aria-hidden="true" />
              {analysis.missing?.length || 0} missing details are listed for follow-up
            </li>
          </ul>
          <button
            type="button"
            className="btn btn-primary btn-lg"
            onClick={onGenerate}
            disabled={generating}
          >
            {generating ? (
              <Loader2 size={17} className="spin" aria-hidden="true" />
            ) : (
              <Sparkles size={17} aria-hidden="true" />
            )}
            {generating ? 'Generating brief…' : 'Generate project brief'}
          </button>
          {generating ? (
            <p className="loading-hint" role="status" aria-live="polite">
              Building the brief from the analysed findings. This can take a few seconds.
            </p>
          ) : null}
          {error ? (
            <div className="empty-error">
              <ErrorBanner message={error.message} onRetry={error.retry} />
            </div>
          ) : null}
          <p className="empty-footnote">
            Every section can be edited after generation. Changes are saved in this tab.
          </p>
        </section>
      </div>
    );
  }

  const meta = brief.meta;
  const checklistTotal = checklist.length;
  const checklistDone = checklist.filter((item) => item.status === 'completed').length;

  const handleRefine = async (event) => {
    event.preventDefault();
    const value = instructions.trim();
    if (!value) {
      setInstructionsError('Add a short instruction so BriefReady knows what to change.');
      return;
    }
    setInstructionsError('');
    const ok = await onRefine(value);
    if (ok) setInstructions('');
  };

  return (
    <div className="view-stack">
      {meta?.fallback_notice ? (
        <Notice variant="warning" title="Development fallback output">
          {meta.fallback_notice}
        </Notice>
      ) : null}
      {meta?.is_ai_generated ? (
        <Notice variant="ai" title="AI-generated brief">
          Review every section before sharing. You can edit each field below, and your changes
          are saved in this tab.
        </Notice>
      ) : null}
      {!meta?.is_ai_generated && !meta?.fallback_notice ? (
        <Notice variant="info" title="Editable brief">
          Every section below is editable. Changes are saved in this tab.
        </Notice>
      ) : null}

      {error ? <ErrorBanner message={error.message} onRetry={error.retry} /> : null}

      <form className="refine-card" onSubmit={handleRefine} noValidate>
        <label htmlFor="refine-instructions" className="field-label">
          Refine this brief <span className="optional">(optional instructions)</span>
        </label>
        <p className="field-help">
          Describe a change, for example &ldquo;Make the tone more formal&rdquo; or &ldquo;Add a
          launch milestone to the timeline&rdquo;. BriefReady uses your current edits as context.
        </p>
        <div className="refine-row">
          <input
            id="refine-instructions"
            type="text"
            className={`text-input ${instructionsError ? 'input-invalid' : ''}`}
            value={instructions}
            onChange={(event) => {
              setInstructions(event.target.value);
              if (instructionsError) setInstructionsError('');
            }}
            maxLength={2000}
            placeholder="e.g. Add a handover and training session to the deliverables"
            disabled={refining || generating}
            aria-invalid={instructionsError ? 'true' : 'false'}
            aria-describedby={instructionsError ? 'refine-error' : undefined}
          />
          <button
            type="submit"
            className="btn btn-secondary"
            disabled={refining || generating}
          >
            {refining ? (
              <Loader2 size={16} className="spin" aria-hidden="true" />
            ) : (
              <RefreshCw size={15} aria-hidden="true" />
            )}
            {refining ? 'Refining…' : 'Refine brief'}
          </button>
        </div>
        {instructionsError ? (
          <p id="refine-error" className="input-error" role="alert">
            <AlertCircle size={15} aria-hidden="true" />
            <span>{instructionsError}</span>
          </p>
        ) : null}
        {refining ? (
          <p className="loading-hint" role="status" aria-live="polite">
            Updating the brief with your instructions…
          </p>
        ) : null}
      </form>

      <div className="view-actions">
        {brief.stale ? <p role="alert"><mark>This brief is out of date: it was not rebuilt after the last client reply.</mark></p> : null}
        <button type="button" className="btn btn-secondary btn-sm" onClick={onGenerate} disabled={generating || refining}>
          {generating ? 'Regenerating…' : 'Regenerate brief'}
        </button>
        <small>Replaces your edits to the brief.</small>
      </div>

      <section className={`panel brief-section${detailsUpdated ? ' is-updated' : ''}`} aria-labelledby="brief-details-title">
        <div className="brief-section-head">
          <span className="section-number" aria-hidden="true">
            1
          </span>
          <div>
            <h2 className="brief-section-title" id="brief-details-title">
              Project overview and objective
            </h2>
            <p className="brief-section-subtitle">
              Edit the project title, overview and objective. Unclear goals stay marked as to be
              confirmed.
            </p>
          </div>
        </div>
        <div className="brief-section-body form-grid">
          <div className="field field-full">
            <label htmlFor="brief-title" className="field-label">
              Project title
            </label>
            <input
              id="brief-title"
              type="text"
              className="text-input text-input-lg"
              value={brief.project_title || ''}
              onChange={(event) => onUpdate({ project_title: event.target.value })}
              placeholder="Project title"
            />
          </div>
          <div className="field field-full">
            <label htmlFor="brief-overview" className="field-label">
              1. Project overview
            </label>
            <AutoTextarea
              id="brief-overview"
              value={brief.project_overview || ''}
              onChange={(event) => onUpdate({ project_overview: event.target.value })}
              placeholder="Short summary of the project in plain language"
              rows={3}
            />
          </div>
          <div className="field field-full">
            <label htmlFor="brief-objective" className="field-label">
              2. Project objective
            </label>
            <AutoTextarea
              id="brief-objective"
              value={brief.project_objective || ''}
              onChange={(event) => onUpdate({ project_objective: event.target.value })}
              placeholder="What the project must achieve for the client"
              rows={3}
            />
          </div>
        </div>
      </section>

      <BriefSection
        number="3"
        title="Confirmed scope"
        description="Only requirements explicitly stated by the client. Do not add assumptions here."
      >
        <EditableTextList
          items={brief.confirmed_scope}
          onChange={(items) => onUpdate({ confirmed_scope: items })}
          placeholder="Confirmed requirement"
          addLabel="Add confirmed requirement"
          emptyText="No confirmed scope yet."
          itemLabel="Confirmed scope item"
        />
      </BriefSection>

      <BriefSection
        number="4"
        title="Unresolved requirements"
        description="Mentioned by the client but still unclear. Keep these open until the client confirms them."
      >
        <EditableTextList
          items={brief.unresolved_requirements}
          onChange={(items) => onUpdate({ unresolved_requirements: items })}
          placeholder="Unresolved requirement"
          addLabel="Add unresolved requirement"
          emptyText="No unresolved requirements."
          itemLabel="Unresolved requirement"
        />
      </BriefSection>

      <BriefSection
        number="5"
        title="Missing information"
        description="Details not supplied in the original request. Use the client questions to collect them."
      >
        <EditableTextList
          items={brief.missing_information}
          onChange={(items) => onUpdate({ missing_information: items })}
          placeholder="Missing information"
          addLabel="Add missing item"
          emptyText="No missing information recorded."
          itemLabel="Missing information item"
        />
      </BriefSection>

      <BriefSection
        number="6"
        title="Deliverables"
        description="Derived from confirmed requirements. Unresolved deliverables stay marked as To be confirmed."
      >
        <EditableDeliverables
          items={brief.deliverables}
          onChange={(items) => onUpdate({ deliverables: items })}
        />
      </BriefSection>

      <BriefSection
        number="7"
        title="Timeline"
        description="Explicit dates only. ASAP or unknown deadlines appear as Exact project deadline: To be confirmed."
      >
        <EditableTextList
          items={brief.timeline}
          onChange={(items) => onUpdate({ timeline: items })}
          placeholder="e.g. Exact project deadline: To be confirmed."
          addLabel="Add timeline item"
          emptyText="No timeline items yet. Add milestones, or add the deadline line above."
          itemLabel="Timeline item"
        />
      </BriefSection>

      <BriefSection
        number="8"
        title="Client responsibilities"
        description="Distinguish confirmed commitments from suggested items. Do not mark a suggestion as confirmed without the client's agreement."
      >
        <EditableResponsibilities
          items={brief.client_responsibilities}
          onChange={(items) => onUpdate({ client_responsibilities: items })}
        />
      </BriefSection>

      <BriefSection
        number="9"
        title="Assumptions and dependencies"
        description="Suggested assumptions and prerequisites. Keep each suggestion clearly labelled."
      >
        <EditableTextList
          items={brief.assumptions_and_dependencies}
          onChange={(items) => onUpdate({ assumptions_and_dependencies: items })}
          placeholder="Assumption or dependency"
          addLabel="Add assumption or dependency"
          emptyText="No assumptions or dependencies recorded."
          itemLabel="Assumption or dependency"
        />
      </BriefSection>

      <BriefSection
        number="10"
        title="Definition of done"
        description="Acceptance criteria that describe when the work is complete. These are suggestions until the client approves them."
      >
        <div className="acceptance-note">
          <Info size={16} aria-hidden="true" />
          <span>{brief.definition_of_done_note || SUGGESTED_ACCEPTANCE_NOTE}</span>
        </div>
        <EditableTextList
          items={brief.definition_of_done}
          onChange={(items) => onUpdate({ definition_of_done: items })}
          placeholder="Acceptance criterion"
          addLabel="Add acceptance criterion"
          emptyText="No acceptance criteria yet."
          itemLabel="Acceptance criterion"
        />
      </BriefSection>

      <section className="panel checklist-link-card" aria-label="Deliverables checklist summary">
        <div className="checklist-link-main">
          <span className="empty-icon small" aria-hidden="true">
            <ListChecks size={18} />
          </span>
          <div>
            <h3 className="brief-section-title">Deliverables checklist</h3>
            <p className="brief-section-subtitle">
              {checklistTotal === 0
                ? 'No checklist tasks yet. Add tasks in the checklist tab.'
                : `${checklistDone} of ${checklistTotal} tasks completed. Edit status, notes and source labels in the checklist tab.`}
            </p>
          </div>
        </div>
        <button type="button" className="btn btn-secondary btn-sm" onClick={onOpenChecklist}>
          Open checklist
          <ArrowRight size={15} aria-hidden="true" />
        </button>
      </section>
    </div>
  );
}
