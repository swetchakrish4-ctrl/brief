import { downloadBriefPdf } from '../utils/pdf';
import {
  ClipboardCheck,
  Copy,
  Download,
  FileText,
  ListChecks,
  MessageSquare,
} from 'lucide-react';
import AnalysisView from './AnalysisView';
import BriefView from './BriefView';
import ChecklistView from './ChecklistView';
import QuestionsView from './QuestionsView';
import Notice from './Notice';
import { TABS } from '../utils/constants';

const TAB_ICONS = {
  analysis: ClipboardCheck,
  brief: FileText,
  checklist: ListChecks,
  questions: MessageSquare,
};

function formatAnalysedAt(value) {
  if (!value) return '';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '';
  return date.toLocaleString(undefined, {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export default function Workspace({
  analysis,
  brief,
  checklist,
  questions,
  requestText,
  activeTab,
  onTabChange,
  onCopyBrief,
  onDownloadBriefMd,
  onDownloadBriefTxt,
  briefGenerating,
  briefRefining,
  briefError,
  onGenerateBrief,
  onRefineBrief,
  onUpdateBrief,
  onOpenChecklist,
  onChecklistChange,
  onQuestionsChange,
  onGenerateQuestions,
  questionsGenerating,
  questionsError,
  onNotify,
}) {
  const meta = analysis.meta || {};
  const projectTitle =
    (brief?.project_title || '').trim() || analysis.project_title || 'Project analysis';
  const analysedAt = formatAnalysedAt(meta.analysed_at);
  const isFallback = meta.engine === 'development_fallback';
  const totalFindings =
    (analysis.confirmed?.length || 0) +
    (analysis.unclear?.length || 0) +
    (analysis.missing?.length || 0);

  const tabCounts = {
    analysis: totalFindings,
    checklist: checklist.length,
    questions: questions.length,
  };

  const handleTabKeyDown = (event, index) => {
    let nextIndex = null;
    if (event.key === 'ArrowRight') nextIndex = (index + 1) % TABS.length;
    else if (event.key === 'ArrowLeft') nextIndex = (index - 1 + TABS.length) % TABS.length;
    else if (event.key === 'Home') nextIndex = 0;
    else if (event.key === 'End') nextIndex = TABS.length - 1;
    if (nextIndex === null) return;
    event.preventDefault();
    const next = TABS[nextIndex];
    onTabChange(next.id);
    window.requestAnimationFrame(() => {
      document.getElementById(`tab-${next.id}`)?.focus();
    });
  };

  const briefBusy = briefGenerating || briefRefining;

  return (
    <main id="main-content" className="workspace">
      <div className="container workspace-inner">
        <div className="workspace-top">
          <div className="workspace-title-block">
            <p className="eyebrow eyebrow-small">Project workspace</p>
            <h1 className="workspace-title">{projectTitle}</h1>
            <div className="workspace-meta">
              <span className={`badge ${isFallback ? 'badge-fallback' : 'badge-ai'}`}>
                {isFallback ? 'Development fallback' : 'AI analysis'}
              </span>
              {meta.provider ? (
                <span className="meta-muted">
                  {meta.provider}
                  {meta.model ? ` · ${meta.model}` : ''}
                </span>
              ) : null}
              {analysedAt ? <span className="meta-muted">Analysed {analysedAt}</span> : null}
            </div>
          </div>

          <div className="export-bar" role="group" aria-label="Export project brief">
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={onCopyBrief}
              disabled={!brief || briefBusy}
              title={!brief ? 'Generate the project brief first' : 'Copy the project brief as Markdown'}
            >
              <Copy size={15} aria-hidden="true" />
              Copy brief
            </button>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={onDownloadBriefMd}
              disabled={!brief || briefBusy}
              title={!brief ? 'Generate the project brief first' : 'Download the brief as Markdown'}
            >
              <Download size={15} aria-hidden="true" />
              Download .md
            </button>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={onDownloadBriefTxt}
              disabled={!brief || briefBusy}
              title={!brief ? 'Generate the project brief first' : 'Download the brief as plain text'}
            >
              <Download size={15} aria-hidden="true" />
              Download .txt
            </button>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => {
                onNotify('Creating your PDF…', 'success');
                downloadBriefPdf(brief)
                  .then(() => onNotify('PDF downloaded.', 'success'))
                  .catch(() => onNotify('Could not create the PDF.'));
              }}
              disabled={!brief || briefBusy}
              title={!brief ? 'Generate the project brief first' : 'Download the brief as PDF'}
            >
              <Download size={15} aria-hidden="true" />
              Download PDF
            </button>
          </div>
        </div>

        {meta.fallback_notice ? (
          <Notice variant="warning" title="Development fallback — not AI analysis">
            {meta.fallback_notice}
          </Notice>
        ) : meta.is_ai_generated ? (
          <Notice variant="ai" title="AI-generated analysis">
            Confirmed and unclear items show their source wording when available. Review each
            interpretation before sharing the results.
          </Notice>
        ) : null}

        <div className="tabs" role="tablist" aria-label="Project views">
          {TABS.map((tab, index) => {
            const Icon = TAB_ICONS[tab.id];
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                role="tab"
                id={`tab-${tab.id}`}
                aria-selected={isActive}
                aria-controls={`panel-${tab.id}`}
                tabIndex={isActive ? 0 : -1}
                className={`tab ${isActive ? 'is-active' : ''}`}
                onClick={() => onTabChange(tab.id)}
                onKeyDown={(event) => handleTabKeyDown(event, index)}
              >
                <Icon size={16} aria-hidden="true" />
                <span>{tab.label}</span>
                {tabCounts[tab.id] !== undefined ? (
                  <span className="tab-count">{tabCounts[tab.id]}</span>
                ) : null}
              </button>
            );
          })}
        </div>

        <div
          className="tab-panel"
          role="tabpanel"
          id={`panel-${activeTab}`}
          aria-labelledby={`tab-${activeTab}`}
        >
          {activeTab === 'analysis' ? (
            <AnalysisView
              analysis={analysis}
              requestText={requestText}
              questionsCount={questions.length}
              checklistCount={checklist.length}
            />
          ) : null}

          {activeTab === 'brief' ? (
            <BriefView
              analysis={analysis}
              brief={brief}
              checklist={checklist}
              generating={briefGenerating}
              refining={briefRefining}
              error={briefError}
              onGenerate={onGenerateBrief}
              onRefine={onRefineBrief}
              onUpdate={onUpdateBrief}
              onOpenChecklist={onOpenChecklist}
            />
          ) : null}

          {activeTab === 'checklist' ? (
            <ChecklistView
              checklist={checklist}
              projectTitle={projectTitle}
              onChange={onChecklistChange}
              onNotify={onNotify}
            />
          ) : null}

          {activeTab === 'questions' ? (
            <QuestionsView
              questions={questions}
              projectTitle={projectTitle}
              onChange={onQuestionsChange}
              onGenerate={onGenerateQuestions}
              generating={questionsGenerating}
              error={questionsError}
              onNotify={onNotify}
            />
          ) : null}
        </div>
      </div>
    </main>
  );
}
