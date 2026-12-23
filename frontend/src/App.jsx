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

  const [briefGenerating, setBriefGenerating] = useState(false);
  const [briefRefining, setBriefRefining] = useState(false);
  const [briefError, setBriefError] = useState(null);

  const [questionsGenerating, setQuestionsGenerating] = useState(false);
  const [questionsError, setQuestionsError] = useState(null);

  const [newRequestOpen, setNewRequestOpen] = useState(false);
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

  // Keep the session in this browser so edits survive a page refresh.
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

  const runAnalyze = async () => {
    const validationMessage = validateRequestText(requestText);
    if (validationMessage) {
      setInputError(validationMessage);
      setAnalysisError('');
      return;
    }
    setInputError('');
    setAnalysisError('');
    setAnalysisLoading(true);
    try {
      const data = await api.analyzeRequest(requestText);
      setAnalysis(data);
      setBrief(null);
      setChecklist(normalizeChecklistForUi(data.checklist));
      setQuestions(normalizeQuestionsForUi(data.client_questions));
      setBriefError(null);
      setQuestionsError(null);
      setActiveTab('analysis');
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } catch (error) {
      setAnalysisError(
        error?.message || 'The analysis could not be completed. Please try again.',
      );
    } finally {
      setAnalysisLoading(false);
    }
  };

  async function runGenerateBrief() {
    if (!analysis) return;
    setBriefGenerating(true);
    setBriefError(null);
    try {
      const data = await api.generateBrief({ analysis });
      const normalized = normalizeBriefForUi(data);
      if (!normalized) return;
      const nextChecklist = normalized.checklist.length
        ? normalized.checklist
        : checklist;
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
      const nextChecklist = normalized.checklist.length
        ? normalized.checklist
        : checklist;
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
      ) : (
        <Landing
          requestText={requestText}
          onRequestTextChange={handleTextChange}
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
        description="This clears the current analysis, brief, checklist and questions from this browser. Copy or download anything you need first."
        confirmLabel="Start new request"
        cancelLabel="Keep current results"
        onConfirm={resetAll}
        onCancel={() => setNewRequestOpen(false)}
        danger
      />
    </div>
  );
}
