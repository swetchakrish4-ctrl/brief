import { useCallback, useEffect, useRef, useState } from 'react';
import Footer from './components/Footer';
import Header from './components/Header';
import Landing from './components/Landing';
import Modal from './components/Modal';
import Toast from './components/Toast';
import Workspace from './components/Workspace';
import * as api from './services/api';
import { SAMPLE_REQUEST } from './utils/constants';
import {
  briefFileName,
  buildBriefMarkdown,
  buildBriefText,
  copyText,
  downloadTextFile,
} from './utils/export';
import {
  normalizeBriefForUi,
  normalizeChecklistForUi,
  normalizeQuestionsForUi,
  toBriefDraftPayload,
} from './utils/normalize';
import { withRetry } from './utils/retry';
import { changedSections, diffAnalysis, sameTask } from './utils/diff';
import { ChangedSections } from './utils/changedContext';
import FollowUp from './components/FollowUp';
import SaveStatus from './components/SaveStatus';
import { buildValueHistory, parseThread } from './utils/thread';
import { clearSession, loadSession, saveSession } from './utils/storage';
import { validateRequestText } from './utils/validation';

export default function App() {
  const [initialSession] = useState(() => loadSession());

  const [requestText, setRequestText] = useState(initialSession?.requestText || '');
  const [analysis, setAnalysis] = useState(initialSession?.analysis || null);
  const [brief, setBrief] = useState(() => normalizeBriefForUi(initialSession?.brief));
  const [checklist, setChecklist] = useState(
    () => initialSession?.checklist || [],
  );
  const [questions, setQuestions] = useState(
    () => initialSession?.questions || [],
  );
  const [activeTab, setActiveTab] = useState('analysis');

  const [inputError, setInputError] = useState('');
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [analysisError, setAnalysisError] = useState('');

  const briefBusyRef = useRef(false);
  const [briefGenerating, setBriefGenerating] = useState(false);
  const [briefRefining, setBriefRefining] = useState(false);
  const [briefError, setBriefError] = useState(null);

  const [questionsGenerating, setQuestionsGenerating] = useState(false);
  const [questionsError, setQuestionsError] = useState(null);

  const [newRequestOpen, setNewRequestOpen] = useState(false);
  const [clientName, setClientName] = useState(() => {
    try { return window.sessionStorage.getItem('briefready.client') || ''; } catch { return ''; }
  });
  const chooseClient = (name) => {
    setClientName(name);
    try { window.sessionStorage.setItem('briefready.client', name); } catch { /* storage off */ }
  };
  const [changes, setChanges] = useState(null);
  // The questions that were asked before the first client reply (kept across reloads).
  const [asked, setAsked] = useState(() => {
    try { return JSON.parse(window.sessionStorage.getItem('briefready.asked')) || []; } catch { return []; }
  });
  const rememberAsked = (list) => {
    setAsked(list);
    try { window.sessionStorage.setItem('briefready.asked', JSON.stringify(list)); } catch { /* storage off */ }
  };
  const [previous, setPrevious] = useState(null);
  const [toast, setToast] = useState(null);
  const toastTimer = useRef(null);

  const notify = useCallback((message, type = 'success') => {
    setToast({ message, type });
    if (toastTimer.current) window.clearTimeout(toastTimer.current);
    toastTimer.current = window.setTimeout(() => setToast(null), 3200);
  }, []);

  useEffect(
    () => () => {
      if (toastTimer.current) window.clearTimeout(toastTimer.current);
    },
    [],
  );

  // Keep the session in this tab so edits survive a page refresh.
  useEffect(() => {
    saveSession({ requestText, analysis, brief, checklist, questions });
  }, [requestText, analysis, brief, checklist, questions]);

  const handleTextChange = (value) => {
    setRequestText(value);
    if (inputError) setInputError('');
    if (analysisError) setAnalysisError('');
  };

  const handleClear = () => {
    handleTextChange('');
    document.getElementById('request-input')?.focus();
  };

  const handleTrySample = () => {
    handleTextChange(SAMPLE_REQUEST);
    window.requestAnimationFrame(() => {
      document.getElementById('request-input')?.focus();
    });
  };

  const runAnalyze = async (followUp) => {
    const isFollowUp = typeof followUp === 'string';
    // A short "maybe later" decides nothing, so keep the current results.
    if (isFollowUp && followUp.split(/\s+/).length <= 6 && !/\d/.test(followUp)
        && /\b(maybe|later|not sure|don'?t know|will check|let me think)\b/i.test(followUp)) {
      notify('That reply does not decide anything yet, so nothing was changed.');
      return false;
    }
    const source = isFollowUp ? `${requestText}\n\nClient reply:\n${followUp}` : requestText;
    const validationMessage = validateRequestText(source);
    if (validationMessage) {
      setInputError(validationMessage);
      setAnalysisError('');
      if (isFollowUp) notify(validationMessage);
      return false;
    }
    setInputError('');
    setAnalysisError('');
    setAnalysisLoading(true);
    try {
      const data = await withRetry(() => api.analyzeRequest(source, clientName));
      setAnalysis(data);
      if (!isFollowUp) setBrief(null);
      const fresh = normalizeChecklistForUi(data.checklist);
      if (isFollowUp) {
        setPrevious({ requestText, analysis, brief, checklist, questions });
        if (!asked.length) rememberAsked(questions);
        const diff = diffAnalysis(analysis, data);
        const dropped = (data.removed_requirements || []).map((t) => new RegExp(`\\b${t}\\b`, 'i'));
        const isDropped = (c) => dropped.some((r) => r.test(`${c.task} ${c.description}`));
        // The new list replaces untouched AI tasks; your added or edited tasks are kept.
        const values = buildValueHistory(parseThread(source));
        const latest = (text) => values.reduce((out, v) => v.steps.slice(0, -1)
          .reduce((t, s) => t.split(s.value).join(v.steps.at(-1).value), out), text);
        const mine = checklist.filter((c) => c.touched && !isDropped(c))
          .map((c) => ({ ...c, task: latest(c.task), description: latest(c.description) }));
        const added = fresh.filter((c) => !checklist.some((o) => sameTask(o, c)));
        const nextChecklist = [
          ...mine,
          ...fresh.filter((c) => !mine.some((m) => sameTask(m, c)))
            .map((c, i) => ({ ...c, id: `new-${Date.now()}-${i}` })),
        ];
        const gone = checklist.filter((c) => !nextChecklist.some((n) => sameTask(n, c)));
        setChecklist(nextChecklist);
        setRequestText(source);
        let sections = [];
        if (brief) {
          try {
            const next = normalizeBriefForUi(await withRetry(() => api.generateBrief({ analysis: data })));
            next.checklist = nextChecklist;
            sections = changedSections(brief, next, data.removed_requirements || []);
            setBrief(next);
          } catch {
            setBrief({ ...brief, checklist: nextChecklist, stale: true });
            notify('Analysis updated, but the brief could not be. Regenerate it in the Brief tab.');
          }
        }
        setChanges({ ...diff, tasks: added.map((c) => c.task), dropped: gone.map((c) => c.task), sections });
      } else {
        setChanges(null);
        setPrevious(null);
        rememberAsked([]);
        setChecklist(fresh);
      }
      setQuestions(normalizeQuestionsForUi(data.client_questions));
      setBriefError(null);
      setQuestionsError(null);
      setActiveTab('analysis');
      window.scrollTo({ top: 0, behavior: 'smooth' });
      return true;
    } catch (error) {
      if (isFollowUp) notify(error?.message || 'Update failed. Your results are unchanged.');
      setAnalysisError(
        error?.message || 'The analysis could not be completed. Please try again.',
      );
    } finally {
      setAnalysisLoading(false);
    }
  };

  const undoUpdate = () => {
    setRequestText(previous.requestText);
    setAnalysis(previous.analysis);
    setBrief(previous.brief);
    setChecklist(previous.checklist);
    setQuestions(previous.questions);
    setPrevious(null);
    setChanges(null);
  };

  async function runGenerateBrief() {
    if (!analysis || briefBusyRef.current) return;
    briefBusyRef.current = true;
    setBriefGenerating(true);
    setBriefError(null);
    try {
      const data = await withRetry(() => api.generateBrief({ analysis }));
      const normalized = normalizeBriefForUi(data);
      if (!normalized) return;
      // Regenerating must not wipe task statuses, notes or tasks you added.
      const nextChecklist = checklist.length ? checklist : normalized.checklist;
      normalized.checklist = nextChecklist;
      setBrief(normalized);
      setChecklist(nextChecklist);
      notify('Project brief generated. You can edit every section.', 'success');
    } catch (error) {
      setBriefError({
        message:
          error?.message || 'The brief could not be generated. Please try again.',
        retry: () => runGenerateBrief(),
      });
    } finally {
      briefBusyRef.current = false;
      setBriefGenerating(false);
    }
  }

  async function runRefineBrief(instructions) {
    if (!analysis || !brief) return false;
    setBriefRefining(true);
    setBriefError(null);
    try {
      const data = await api.generateBrief({
        analysis,
        instructions,
        currentBrief: toBriefDraftPayload(brief),
      });
      const normalized = normalizeBriefForUi(data);
      if (!normalized) return false;
      // Regenerating must not wipe task statuses, notes or tasks you added.
      const nextChecklist = brief || !normalized.checklist.length ? checklist : normalized.checklist;
      normalized.checklist = nextChecklist;
      setBrief(normalized);
      setChecklist(nextChecklist);
      notify('Brief updated with your instructions.', 'success');
      return true;
    } catch (error) {
      setBriefError({
        message:
          error?.message ||
          'The brief could not be refined. Your current edits are safe.',
        retry: () => runRefineBrief(instructions),
      });
      return false;
    } finally {
      setBriefRefining(false);
    }
  }

  const handleUpdateBrief = (patch) => {
    setBrief((prev) => (prev ? { ...prev, ...patch } : prev));
  };

  const handleChecklistChange = (next) => {
    const before = new Map(checklist.map((c) => [c.id, JSON.stringify(c)]));
    next = next.map((c) => (before.get(c.id) === JSON.stringify(c) ? c : { ...c, touched: true }));
    setChecklist(next);
    setBrief((prev) => (prev ? { ...prev, checklist: next } : prev));
  };

  const handleQuestionsChange = (next) => {
    setQuestions(next);
  };

  async function runGenerateQuestions() {
    if (!analysis) return false;
    setQuestionsGenerating(true);
    setQuestionsError(null);
    try {
      const data = await api.generateQuestions({ analysis });
      const nextQuestions = normalizeQuestionsForUi([
        ...(data.high || []),
        ...(data.medium || []),
        ...(data.low || []),
      ]);
      setQuestions(nextQuestions);
      notify(
        nextQuestions.length
          ? 'Client questions generated.'
          : 'No client questions were generated. You can add your own.',
        nextQuestions.length ? 'success' : 'error',
      );
      return true;
    } catch (error) {
      setQuestionsError({
        message:
          error?.message ||
          'The questions could not be generated. Your current questions are safe.',
        retry: () => runGenerateQuestions(),
      });
      return false;
    } finally {
      setQuestionsGenerating(false);
    }
  }

  const handleCopyBrief = async () => {
    if (!brief) return;
    try {
      await copyText(buildBriefMarkdown(brief));
      notify('Project brief copied to clipboard.', 'success');
    } catch (error) {
      notify(error?.message || 'Copy failed. Please try again.', 'error');
    }
  };

  const handleDownloadBriefMd = () => {
    if (!brief) return;
    try {
      downloadTextFile(
        briefFileName(brief, 'md'),
        buildBriefMarkdown(brief),
        'text/markdown;charset=utf-8',
      );
      notify('Project brief downloaded as Markdown.', 'success');
    } catch (error) {
      notify(error?.message || 'Download failed. Please try again.', 'error');
    }
  };

  const handleDownloadBriefTxt = () => {
    if (!brief) return;
    try {
      downloadTextFile(
        briefFileName(brief, 'txt'),
        buildBriefText(brief),
        'text/plain;charset=utf-8',
      );
      notify('Project brief downloaded as text.', 'success');
    } catch (error) {
      notify(error?.message || 'Download failed. Please try again.', 'error');
    }
  };

  const resetAll = () => {
    clearSession();
    rememberAsked([]);
    setAnalysis(null);
    setBrief(null);
    setChecklist([]);
    setQuestions([]);
    setRequestText('');
    setActiveTab('analysis');
    setInputError('');
    setAnalysisError('');
    setBriefError(null);
    setQuestionsError(null);
    setBriefGenerating(false);
    setBriefRefining(false);
    setQuestionsGenerating(false);
    setNewRequestOpen(false);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleNewRequest = () => {
    if (analysis) {
      setNewRequestOpen(true);
      return;
    }
    resetAll();
  };

  // Browser Back would leave the app, so ask about starting a new request instead.
  const hasResults = Boolean(analysis);
  useEffect(() => {
    if (!hasResults) return undefined;
    if (!window.history.state?.briefready) window.history.pushState({ briefready: true }, '');
    const onBack = () => {
      if (window.location.hash) return; // in-page links such as "Skip to main content"
      window.history.pushState({ briefready: true }, '');
      handleNewRequest();
    };
    window.addEventListener('popstate', onBack);
    return () => window.removeEventListener('popstate', onBack);
  }, [hasResults]);

  return (
    <div className="app-shell" id="top">
      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>
      <Header
        landing={!analysis}
        showNewRequest={Boolean(analysis)}
        onNewRequest={handleNewRequest}
      />

      {analysis ? (
        <SaveStatus watch={JSON.stringify([requestText, brief, checklist, questions])} onClear={handleNewRequest} />
      ) : null}

      {analysis ? (
        <FollowUp text={requestText} changes={changes} loading={analysisLoading} onSubmit={runAnalyze} analysis={analysis} onUndo={previous ? undoUpdate : null} asked={asked} />
      ) : null}

      {analysis ? (
        <ChangedSections.Provider value={changes?.sections || []}>
        <Workspace
          analysis={analysis}
          brief={brief}
          checklist={checklist}
          questions={questions}
          requestText={requestText}
          activeTab={activeTab}
          onTabChange={setActiveTab}
          onCopyBrief={handleCopyBrief}
          onDownloadBriefMd={handleDownloadBriefMd}
          onDownloadBriefTxt={handleDownloadBriefTxt}
          briefGenerating={briefGenerating}
          briefRefining={briefRefining}
          briefError={briefError}
          onGenerateBrief={runGenerateBrief}
          onRefineBrief={runRefineBrief}
          onUpdateBrief={handleUpdateBrief}
          onOpenChecklist={() => setActiveTab('checklist')}
          onChecklistChange={handleChecklistChange}
          onQuestionsChange={handleQuestionsChange}
          onGenerateQuestions={runGenerateQuestions}
          questionsGenerating={questionsGenerating}
          questionsError={questionsError}
          onNotify={notify}
        />
        </ChangedSections.Provider>
      ) : (
        <Landing
          requestText={requestText}
          onRequestTextChange={handleTextChange}
          clientName={clientName}
          onClientChange={chooseClient}
          onClear={handleClear}
          onTrySample={handleTrySample}
          onAnalyze={runAnalyze}
          loading={analysisLoading}
          inputError={inputError}
          actionError={analysisError}
        />
      )}

      <Footer />

      <Toast toast={toast} />

      <Modal
        open={newRequestOpen}
        title="Start a new request?"
        description="This clears the current analysis, brief, checklist and questions from this tab. Copy or download anything you need first."
        confirmLabel="Start new request"
        cancelLabel="Keep current results"
        onConfirm={resetAll}
        onCancel={() => setNewRequestOpen(false)}
        danger
      />
    </div>
  );
}
