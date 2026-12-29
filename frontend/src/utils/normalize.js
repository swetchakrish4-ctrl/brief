import {
  CHECKLIST_STATUSES,
  PRIORITY_ORDER,
  SUGGESTED_ACCEPTANCE_NOTE,
} from './constants';

let localCounter = 0;

function localId(prefix) {
  localCounter += 1;
  return `${prefix}-local-${Date.now()}-${localCounter}`;
}

export function createLocalId(prefix) {
  return localId(prefix);
}

export function normalizeChecklistForUi(items) {
  return (Array.isArray(items) ? items : []).map((item) => {
    const status = CHECKLIST_STATUSES.includes(item?.status) ? item.status : 'not_started';
    const source = ['confirmed', 'to_be_confirmed', 'suggested'].includes(
      item?.source_classification,
    )
      ? item.source_classification
      : 'to_be_confirmed';
    return {
      id: typeof item?.id === 'string' && item.id ? item.id : localId('task'),
      task: typeof item?.task === 'string' ? item.task : '',
      description: typeof item?.description === 'string' ? item.description : '',
      status,
      source_classification: source,
      related_finding_id:
        typeof item?.related_finding_id === 'string' && item.related_finding_id
          ? item.related_finding_id
          : null,
      touched: Boolean(item?.touched),
      notes: typeof item?.notes === 'string' ? item.notes : '',
    };
  });
}

export function normalizeQuestionsForUi(questions) {
  return (Array.isArray(questions) ? questions : [])
    .filter((item) => item && typeof item === 'object')
    .map((item, index) => ({
      id: typeof item.id === 'string' && item.id ? item.id : localId(`q${index}`),
      question: typeof item.question === 'string' ? item.question : '',
      reason: typeof item.reason === 'string' ? item.reason : '',
      priority: PRIORITY_ORDER.includes(item.priority) ? item.priority : 'medium',
      related_requirement:
        typeof item.related_requirement === 'string' ? item.related_requirement : '',
      related_finding_id:
        typeof item.related_finding_id === 'string' && item.related_finding_id
          ? item.related_finding_id
          : null,
    }));
}

export function groupQuestions(questions) {
  const groups = { high: [], medium: [], low: [] };
  for (const item of questions || []) {
    const key = PRIORITY_ORDER.includes(item?.priority) ? item.priority : 'medium';
    groups[key].push(item);
  }
  return groups;
}

export function normalizeBriefForUi(brief) {
  if (!brief || typeof brief !== 'object') return null;
  return {
    stale: Boolean(brief.stale),
    project_title: typeof brief.project_title === 'string' ? brief.project_title : '',
    project_overview: typeof brief.project_overview === 'string' ? brief.project_overview : '',
    project_objective: typeof brief.project_objective === 'string' ? brief.project_objective : '',
    confirmed_scope: Array.isArray(brief.confirmed_scope) ? brief.confirmed_scope : [],
    unresolved_requirements: Array.isArray(brief.unresolved_requirements)
      ? brief.unresolved_requirements
      : [],
    missing_information: Array.isArray(brief.missing_information)
      ? brief.missing_information
      : [],
    deliverables: (Array.isArray(brief.deliverables) ? brief.deliverables : []).map((item) => ({
      title: typeof item?.title === 'string' ? item.title : '',
      description: typeof item?.description === 'string' ? item.description : '',
      status: item?.status === 'To be confirmed' ? 'To be confirmed' : 'Confirmed',
    })),
    timeline: Array.isArray(brief.timeline) ? brief.timeline : [],
    client_responsibilities: (
      Array.isArray(brief.client_responsibilities) ? brief.client_responsibilities : []
    ).map((item) => ({
      responsibility: typeof item?.responsibility === 'string' ? item.responsibility : '',
      status: item?.status === 'Confirmed' ? 'Confirmed' : 'Suggested',
      notes: typeof item?.notes === 'string' ? item.notes : '',
    })),
    assumptions_and_dependencies: Array.isArray(brief.assumptions_and_dependencies)
      ? brief.assumptions_and_dependencies
      : [],
    definition_of_done: Array.isArray(brief.definition_of_done)
      ? brief.definition_of_done
      : [],
    checklist: normalizeChecklistForUi(brief.checklist),
    definition_of_done_note:
      typeof brief.definition_of_done_note === 'string' && brief.definition_of_done_note
        ? brief.definition_of_done_note
        : SUGGESTED_ACCEPTANCE_NOTE,
    meta: brief.meta && typeof brief.meta === 'object' ? brief.meta : null,
  };
}

/** Convert edited brief + checklist back to the BriefDraft shape the API accepts. */
export function toBriefDraftPayload(brief) {
  if (!brief) return null;
  return {
    project_title: brief.project_title || '',
    project_overview: brief.project_overview || '',
    project_objective: brief.project_objective || '',
    confirmed_scope: brief.confirmed_scope || [],
    unresolved_requirements: brief.unresolved_requirements || [],
    missing_information: brief.missing_information || [],
    deliverables: brief.deliverables || [],
    timeline: brief.timeline || [],
    client_responsibilities: (brief.client_responsibilities || []).map((item) => ({
      responsibility: item.responsibility || '',
      status: item.status === 'Confirmed' ? 'Confirmed' : 'Suggested',
      notes: item.notes || null,
    })),
    assumptions_and_dependencies: brief.assumptions_and_dependencies || [],
    definition_of_done: brief.definition_of_done || [],
    checklist: (brief.checklist || []).map((item) => ({
      id: item.id || '',
      task: item.task || '',
      description: item.description || '',
      status: item.status || 'not_started',
      source_classification: item.source_classification || 'to_be_confirmed',
      related_finding_id: item.related_finding_id || null,
      notes: item.notes || null,
    })),
  };
}
