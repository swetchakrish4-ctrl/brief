import {
  CHECKLIST_SOURCE_LABELS,
  CHECKLIST_STATUS_LABELS,
  PRIORITY_LABELS,
  PRIORITY_SHORT,
  SUGGESTED_ACCEPTANCE_NOTE,
} from './constants';
import { groupQuestions } from './normalize';

function text(value) {
  return typeof value === 'string' ? value.trim() : '';
}

function nonEmpty(items) {
  return (Array.isArray(items) ? items : []).map(text).filter(Boolean);
}

function slugify(value) {
  const slug = text(value)
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 40);
  return slug || 'project';
}

function bulletList(items, placeholder) {
  const cleaned = nonEmpty(items);
  if (!cleaned.length) return [placeholder];
  return cleaned.map((item) => `- ${item}`);
}

function numberedList(items, placeholder) {
  const cleaned = nonEmpty(items);
  if (!cleaned.length) return [placeholder];
  return cleaned.map((item, index) => `${index + 1}. ${item}`);
}

// ---------------------------------------------------------------------------
// Project brief
// ---------------------------------------------------------------------------

export function buildBriefMarkdown(brief) {
  if (!brief) return '';
  const title = text(brief.project_title) || 'Project Brief';
  const lines = [];

  const section = (heading, blocks) => {
    lines.push(`## ${heading}`, '', ...blocks, '');
  };

  lines.push(`# ${title}`, '');
  lines.push('_Generated with BriefReady. Review AI-generated content before sharing._', '');

  section('1. Project Overview', [text(brief.project_overview) || 'To be confirmed.']);
  section('2. Project Objective', [
    text(brief.project_objective) || 'To be confirmed with the client.',
  ]);
  section('3. Confirmed Scope', bulletList(brief.confirmed_scope, '_None identified._'));
  section('4. Unresolved Requirements', bulletList(brief.unresolved_requirements, '_None identified._'));
  section('5. Missing Information', bulletList(brief.missing_information, '_None identified._'));

  const deliverables = (brief.deliverables || []).filter((item) => text(item?.title));
  const deliverableLines = deliverables.length
    ? deliverables.flatMap((item) => {
        const head = `- **${text(item.title)}** — ${item.status || 'Confirmed'}`;
        const detail = text(item.description);
        return detail ? [head, `  ${detail}`] : [head];
      })
    : ['_No deliverables recorded._'];
  section('6. Deliverables', deliverableLines);

  const timelineLines = nonEmpty(brief.timeline);
  section(
    '7. Timeline',
    timelineLines.length
      ? timelineLines.map((item) => `- ${item}`)
      : ['- Exact project deadline: To be confirmed.'],
  );

  const responsibilities = (brief.client_responsibilities || []).filter((item) =>
    text(item?.responsibility),
  );
  const responsibilityLines = responsibilities.length
    ? responsibilities.flatMap((item) => {
        const head = `- **${item.status || 'Suggested'}:** ${text(item.responsibility)}`;
        const notes = text(item.notes);
        return notes ? [head, `  _${notes}_`] : [head];
      })
    : ['_No responsibilities recorded._'];
  section('8. Client Responsibilities', responsibilityLines);

  section(
    '9. Assumptions and Dependencies',
    bulletList(brief.assumptions_and_dependencies, '_None recorded._'),
  );

  const doneNote = text(brief.definition_of_done_note) || SUGGESTED_ACCEPTANCE_NOTE;
  section('10. Definition of Done', [
    `_${doneNote}_`,
    '',
    ...numberedList(brief.definition_of_done, '_No criteria recorded._'),
  ]);

  return lines.join('\n').trim() + '\n';
}

export function buildBriefText(brief) {
  if (!brief) return '';
  const title = text(brief.project_title) || 'Project Brief';
  const lines = [];
  const heading = (label, index) => {
    lines.push(`${index}. ${label.toUpperCase()}`, '-'.repeat(Math.min(60, label.length + 4)), '');
  };

  lines.push(title.toUpperCase(), '='.repeat(Math.max(title.length, 12)), '');
  lines.push('Generated with BriefReady. Review AI-generated content before sharing.', '');

  heading('Project Overview', 1);
  lines.push(text(brief.project_overview) || 'To be confirmed.', '');

  heading('Project Objective', 2);
  lines.push(text(brief.project_objective) || 'To be confirmed with the client.', '');

  heading('Confirmed Scope', 3);
  lines.push(...bulletList(brief.confirmed_scope, 'None identified.'), '');

  heading('Unresolved Requirements', 4);
  lines.push(...bulletList(brief.unresolved_requirements, 'None identified.'), '');

  heading('Missing Information', 5);
  lines.push(...bulletList(brief.missing_information, 'None identified.'), '');

  heading('Deliverables', 6);
  const deliverables = (brief.deliverables || []).filter((item) => text(item?.title));
  if (!deliverables.length) {
    lines.push('No deliverables recorded.');
  } else {
    for (const item of deliverables) {
      lines.push(`- ${text(item.title)} [${item.status || 'Confirmed'}]`);
      if (text(item.description)) lines.push(`  ${text(item.description)}`);
    }
  }
  lines.push('');

  heading('Timeline', 7);
  const timeline = nonEmpty(brief.timeline);
  lines.push(
    ...(timeline.length
      ? timeline.map((item) => `- ${item}`)
      : ['- Exact project deadline: To be confirmed.']),
    '',
  );

  heading('Client Responsibilities', 8);
  const responsibilities = (brief.client_responsibilities || []).filter((item) =>
    text(item?.responsibility),
  );
  if (!responsibilities.length) {
    lines.push('No responsibilities recorded.');
  } else {
    for (const item of responsibilities) {
      lines.push(`- [${item.status || 'Suggested'}] ${text(item.responsibility)}`);
      if (text(item.notes)) lines.push(`  Note: ${text(item.notes)}`);
    }
  }
  lines.push('');

  heading('Assumptions and Dependencies', 9);
  lines.push(...bulletList(brief.assumptions_and_dependencies, 'None recorded.'), '');

  heading('Definition of Done', 10);
  lines.push(text(brief.definition_of_done_note) || SUGGESTED_ACCEPTANCE_NOTE, '');
  lines.push(...numberedList(brief.definition_of_done, 'No criteria recorded.'), '');

  return lines.join('\n').trim() + '\n';
}

// ---------------------------------------------------------------------------
// Checklist
// ---------------------------------------------------------------------------

export function buildChecklistText(checklist, projectTitle = '') {
  const items = (Array.isArray(checklist) ? checklist : []).filter((item) =>
    text(item?.task),
  );
  const completed = items.filter((item) => item.status === 'completed').length;
  const lines = ['DELIVERABLES CHECKLIST', '=====================', ''];
  if (text(projectTitle)) lines.push(`Project: ${text(projectTitle)}`);
  lines.push(`Progress: ${completed} of ${items.length} completed`, '');

  if (!items.length) {
    lines.push('No checklist items yet.');
    return lines.join('\n').trim() + '\n';
  }

  for (const item of items) {
    const box = item.status === 'completed' ? '[x]' : '[ ]';
    const status = CHECKLIST_STATUS_LABELS[item.status] || 'Not started';
    const source = CHECKLIST_SOURCE_LABELS[item.source_classification] || 'Suggested';
    lines.push(`${box} ${text(item.task)}  [${status} · ${source}]`);
    if (text(item.description)) lines.push(`    ${text(item.description)}`);
    if (text(item.notes)) lines.push(`    Notes: ${text(item.notes)}`);
  }
  return lines.join('\n').trim() + '\n';
}

// ---------------------------------------------------------------------------
// Questions
// ---------------------------------------------------------------------------

export function formatQuestionLine(question, index, includePriorityTag = false) {
  const lines = [];
  const prefix = includePriorityTag
    ? `${index}. [${PRIORITY_SHORT[question.priority] || 'Medium'}] `
    : `${index}. `;
  const main = text(question.question) || 'Question text';
  lines.push(`${prefix}${main}`);
  if (text(question.reason)) lines.push(`   Why: ${text(question.reason)}`);
  if (text(question.related_requirement)) {
    lines.push(`   Related requirement: ${text(question.related_requirement)}`);
  }
  return lines;
}

export function buildQuestionsText(questions, { grouped = true, projectTitle = '' } = {}) {
  const items = (Array.isArray(questions) ? questions : []).filter((item) =>
    text(item?.question),
  );
  const lines = ['CLIENT QUESTIONS', '================', ''];
  if (text(projectTitle)) lines.push(`Project: ${text(projectTitle)}`, '');

  if (!items.length) {
    lines.push('No questions yet.');
    return lines.join('\n').trim() + '\n';
  }

  if (!grouped) {
    items.forEach((item, index) => {
      lines.push(...formatQuestionLine(item, index + 1, true));
    });
    return lines.join('\n').trim() + '\n';
  }

  const groups = groupQuestions(items);
  const order = ['high', 'medium', 'low'];
  let counter = 1;
  for (const priority of order) {
    const group = groups[priority];
    if (!group.length) continue;
    lines.push(`${PRIORITY_LABELS[priority].toUpperCase()} (${group.length})`, '');
    for (const item of group) {
      lines.push(...formatQuestionLine(item, counter, false));
      counter += 1;
    }
    lines.push('');
  }
  return lines.join('\n').trim() + '\n';
}

// ---------------------------------------------------------------------------
// Files and clipboard
// ---------------------------------------------------------------------------

export function briefFileName(brief, extension) {
  const slug = slugify(brief?.project_title);
  return `briefready-${slug}-brief.${extension}`;
}

export function downloadTextFile(fileName, content, mimeType = 'text/plain;charset=utf-8') {
  try {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = fileName;
    link.rel = 'noopener';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch {
    throw new Error('The download could not start. Please try again.');
  }
}

function fallbackCopy(content) {
  const textarea = document.createElement('textarea');
  textarea.value = content;
  textarea.setAttribute('readonly', '');
  textarea.style.position = 'fixed';
  textarea.style.top = '-9999px';
  textarea.style.left = '-9999px';
  document.body.appendChild(textarea);
  textarea.focus();
  textarea.select();
  let ok = false;
  try {
    ok = document.execCommand('copy');
  } catch {
    ok = false;
  }
  document.body.removeChild(textarea);
  if (!ok) {
    throw new Error('Copy failed. Select the text manually and copy it.');
  }
}

export async function copyText(content) {
  if (!content) {
    throw new Error('There is nothing to copy yet.');
  }
  if (typeof navigator !== 'undefined' && navigator.clipboard && window.isSecureContext) {
    try {
      await navigator.clipboard.writeText(content);
      return;
    } catch {
      // Fall through to the legacy copy path.
    }
  }
  try {
    fallbackCopy(content);
  } catch (error) {
    throw new Error(error?.message || 'Copy failed. Please try again.');
  }
}
