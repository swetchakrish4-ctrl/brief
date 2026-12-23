export const SAMPLE_REQUEST =
  "Hey! I need a modern website for my clothing brand. Something clean and attractive, preferably similar to some popular fashion websites. It should have product pages, payment options and maybe a blog. I need it ASAP because we're launching soon. Make sure it works well on mobile too. Let me know the cost.";

export const MIN_REQUEST_CHARS = 10;
export const MAX_REQUEST_CHARS = 10000;

export const PRIVACY_NOTICE_INPUT =
  'Review AI-generated findings before sharing. Do not include confidential information unless you have permission to process it.';

export const PRIVACY_NOTICE_FULL =
  'Your project request is analysed to generate a structured brief. Review the findings before sharing, and avoid including confidential information unless you have permission to process it.';

export const AI_CONTENT_NOTICE =
  'AI-generated content can contain mistakes. Review all findings, labels and quotes before sharing with anyone.';

export const SUGGESTED_ACCEPTANCE_NOTE =
  'Suggested acceptance criteria — client approval required.';

export const PLACEHOLDER_REQUEST = "Paste your client's project request here...";

export const CHECKLIST_STATUSES = ['not_started', 'in_progress', 'completed'];

export const CHECKLIST_STATUS_LABELS = {
  not_started: 'Not started',
  in_progress: 'In progress',
  completed: 'Completed',
};

export const CHECKLIST_SOURCE_LABELS = {
  confirmed: 'Confirmed',
  to_be_confirmed: 'To be confirmed',
  suggested: 'Suggested',
};

export const PRIORITY_ORDER = ['high', 'medium', 'low'];

export const PRIORITY_LABELS = {
  high: 'High priority',
  medium: 'Medium priority',
  low: 'Low priority',
};

export const PRIORITY_SHORT = {
  high: 'High',
  medium: 'Medium',
  low: 'Low',
};

export const ENGINE_LABELS = {
  ai: 'AI analysis',
  development_fallback: 'Development fallback',
  preserved: 'Saved edits',
};

export const TABS = [
  { id: 'analysis', label: 'Analysis' },
  { id: 'brief', label: 'Project brief' },
  { id: 'checklist', label: 'Checklist' },
  { id: 'questions', label: 'Client questions' },
];
