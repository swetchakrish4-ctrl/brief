const DATE = String.raw`\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}`;
const TIME = String.raw`\d{1,2}:\d{2}(?::\d{2})?(?:\s?[APap]\.?[Mm]\.?)?`;
// Android and iOS exports: "[date, time] Name: text" or "date, time - Name: text"
const EXPORT = new RegExp(String.raw`^\u200e?\[?(${DATE}),?\s+(${TIME})\]?\s*(?:-\s*)?([^:]{1,40}):\s*(.*)$`);
// WhatsApp Web copy: "[time, date] Name: text"
const WEB = new RegExp(String.raw`^\[(${TIME}),\s*(${DATE})\]\s*([^:]{1,40}):\s*(.*)$`);
const WROTE = /^On (.+?),?\s+([^,]+?) wrote:$/i;
const CHANGE = /\b(actually|instead|also|change|changed|no longer|remove|drop|cancel|add|scrap|rather|one more|not)\b/i;
const NEGATE = /\b(no|not|remove|drop|cancel|scrap|instead|without|don't|forget)\b/i;
const STOP = new Set(['the', 'and', 'for', 'with', 'want', 'need', 'not', 'can', 'you', 'please', 'instead', 'actually', 'also', 'website', 'site', 'that', 'this', 'will', 'have']);
const terms = (s) => new Set((s.toLowerCase().match(/[a-z]{3,}/g) || []).filter((w) => !STOP.has(w)));

export function parseThread(source) {
  const messages = [];
  const push = (sender, time, text = '') => messages.push({ sender: sender.trim(), time, text });
  for (const raw of source.split('\n')) {
    const line = raw.replace(/^>+\s?/, '').trimEnd();
    let m;
    if ((m = line.match(WEB))) push(m[3], `${m[2]} ${m[1]}`, m[4]);
    else if ((m = line.match(EXPORT))) push(m[3], `${m[1]} ${m[2]}`, m[4]);
    else if ((m = line.match(WROTE))) push(m[2], m[1]);
    else if ((m = line.match(/^From:\s*(.+)$/i))) push(m[1], '');
    else if ((m = line.match(/^Client reply:\s*(.*)$/))) push('Client', 'reply', m[1]);
    else if (messages.length && (m = line.match(/^(?:Date|Sent):\s*(.+)$/i))) messages.at(-1).time = m[1];
    else if (/^(To|Cc|Subject):/i.test(line)) continue;
    else if (messages.length) messages.at(-1).text += `\n${line}`;
    else if (line) push('Original message', '', line);
  }
  // Email threads are usually pasted newest first: sort when every date can be parsed.
  if (/^From:/im.test(source) && messages.every((x) => !Number.isNaN(Date.parse(x.time)))) {
    messages.sort((a, b) => Date.parse(a.time) - Date.parse(b.time));
  }
  return messages;
}

const flat = (s) => String(s).toLowerCase().replace(/\s+/g, ' ').trim();

export function buildTimeline(messages, analysis) {
  const findings = [...(analysis.confirmed || []), ...(analysis.unclear || [])].filter((f) => f.source_quote);
  return messages.map((msg, i) => {
    const body = flat(msg.text);
    const requirements = findings.filter((f) => body.includes(flat(f.source_quote))).map((f) => f.title);
    const late = i > 0 && CHANGE.test(msg.text);
    const mine = terms(msg.text);
    let conflictsWith = null;
    if (i > 0 && NEGATE.test(msg.text)) {
      const at = messages.slice(0, i).findIndex((p) => [...terms(p.text)].some((w) => mine.has(w)));
      if (at >= 0) conflictsWith = at + 1;
    }
    const conflicts = (analysis.potential_contradictions || [])
      .filter((c) => (c.statements || []).some((s) => body.includes(flat(s))))
      .map((c) => c.title);
    return { ...msg, requirements, late, conflictsWith, conflicts };
  });
}

const GENERIC = new Set([...STOP, 'requested', 'functionality', 'provider', 'agreed', 'project', 'feature']);

export function buildHistory(messages, analysis) {
  const removed = analysis.removed_requirements || [];
  const names = [...(analysis.confirmed || []).map((f) => f.title).filter((t) => !/deadline|budget|page count/i.test(t)), ...removed];
  return names.map((name) => {
    const keys = [...terms(name)].filter((w) => !GENERIC.has(w));
    const events = [];
    messages.forEach((m, i) => {
      const body = flat(m.text);
      if (!keys.some((k) => new RegExp(`\\b${k}\\b`).test(body))) return;
      const dropped = removed.includes(name) && NEGATE.test(body);
      let kind = 'mentioned again';
      if (!events.length) kind = 'requested';
      else if (dropped) kind = 'removed';
      else if (CHANGE.test(body)) kind = 'changed';
      events.push({ at: i + 1, kind });
    });
    return { name, events };
  }).filter((h) => h.events.length);
}

const MONTH = '(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*';
const VALUES = [
  ['Deadline', new RegExp(String.raw`\b(\d{1,2}(?:st|nd|rd|th)?\s+${MONTH}|${MONTH}\s+\d{1,2}(?:st|nd|rd|th)?\b|(?:next|this)\s+(?:week|month|monday|tuesday|wednesday|thursday|friday|saturday|sunday))`, 'i')],
  ['Budget', /((?:₹|\brs\.?|\binr|\$)\s?\d[\d,]*(?:\s?(?:k|lakh)\b)?)/i],
  ['Page count', /\b((?:\d+|one|single|two|three|four|five|six|seven|eight|nine|ten)[ -]pages?)\b/i],
];

export function buildValueHistory(messages) {
  return VALUES.map(([name, pattern]) => {
    const steps = [];
    messages.forEach((m, i) => {
      const value = m.text.match(pattern)?.[1];
      if (value && flat(value) !== flat(steps.at(-1)?.value || '')) steps.push({ value, at: i + 1 });
    });
    return { name, steps };
  }).filter((v) => v.steps.length > 1);
}
