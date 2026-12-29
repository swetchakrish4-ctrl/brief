const words = (s) => new Set(String(s).toLowerCase().match(/[a-z]{3,}/g) || []);
const similar = (a, b) => {
  const x = words(a); const y = words(b);
  const shared = [...x].filter((w) => y.has(w)).length;
  return shared > 0 && shared >= Math.min(x.size, y.size) / 2;
};

export function diffAnalysis(before, after) {
  const open = [...(before.unclear || []).map((f) => ({ ...f, was: 'Unclear' })),
    ...(before.missing || []).map((f) => ({ ...f, was: 'Missing' }))];
  const quote = (f) => String(f.source_quote || '').toLowerCase();
  const same = (a, b) => similar(a.title, b.title)
    || Boolean(quote(a) && quote(b) && (quote(a).includes(quote(b)) || quote(b).includes(quote(a))));
  const resolved = []; const added = [];
  for (const f of after.confirmed || []) {
    if ((before.confirmed || []).some((o) => same(o, f))) continue;
    const old = open.find((o) => similar(o.title, f.title));
    if (old) resolved.push(`${f.title} (was ${old.was})`); else added.push(f.title);
  }
  const removed = (before.confirmed || [])
    .filter((f) => !(after.confirmed || []).some((n) => same(n, f)))
    .map((f) => f.title);
  return { resolved, added, removed };
}

const bag = (v) => new Set((JSON.stringify(v)?.toLowerCase().match(/[a-z]{3,}|\d+/g) || [])
  .filter((w) => !['the', 'and', 'for', 'all', 'with', 'confirm', 'ensure', 'project'].includes(w)).map((w) => w.slice(0, 6)));

function overlap(a, b) {
  const x = bag(a); const y = bag(b);
  const shared = [...x].filter((w) => y.has(w)).length;
  return shared / (Math.min(x.size, y.size) || 1);
}

// The AI rewords tasks on every run, so compare meaning-bearing words, not exact titles.
export const sameTask = (a, b) => overlap(a.task, b.task) >= 0.5
  || overlap(`${a.task} ${a.description}`, `${b.task} ${b.description}`) >= 0.5;

const numbers = (v) => (JSON.stringify(v, (k, x) => (k === 'id' || k.endsWith('_id') || k.endsWith('_ids') ? undefined : x))
  ?.match(/\d+/g) || []).sort().join();

// A section counts as changed when a number, a removed feature or much of the wording differs.
export function changedSections(before, after, removed = []) {
  return Object.keys(after)
    .filter((k) => !['checklist', 'meta', 'generated_at', 'stale'].includes(k))
    .filter((k) => {
      const was = JSON.stringify(before[k]) || ''; const now = JSON.stringify(after[k]) || '';
      const dropped = removed.some((t) => was.toLowerCase().includes(t) && !now.toLowerCase().includes(t));
      return dropped || numbers(before[k]) !== numbers(after[k]) || overlap(before[k], after[k]) < 0.6;
    })
    .map((k) => k.replace(/_/g, ' '));
}
