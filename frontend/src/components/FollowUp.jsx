import { useState } from 'react';
import { trackAnswers } from '../utils/answers';
import { buildHistory, buildValueHistory, buildTimeline, parseThread } from '../utils/thread';

export default function FollowUp({ text, changes, loading, onSubmit, analysis, onUndo, asked = [] }) {
  const [reply, setReply] = useState('');
  const answers = text.includes('Client reply:') ? trackAnswers(asked, text) : [];
  const resolved = answers.filter((a) => a.answer).length;
  const messages = buildTimeline(parseThread(text), analysis);
  const history = buildHistory(messages, analysis);
  const values = buildValueHistory(messages);
  const flagged = messages.filter((m) => m.late || m.conflictsWith || m.conflicts.length);

  const update = async () => {
    if (await onSubmit(reply.trim())) setReply('');
  };

  return (
    <section className="container follow-up" aria-label="Client follow-up">
      <label htmlFor="client-reply">Paste the client’s reply to update the analysis</label>
      <textarea id="client-reply" rows={3} value={reply} onChange={(e) => setReply(e.target.value)} />
      <button type="button" className="btn btn-primary btn-sm" onClick={update} disabled={loading || !reply.trim()}>
        {loading ? 'Updating…' : 'Update analysis'}
      </button>
      <small> Updating rebuilds the brief and questions. Use Undo to get your edits back.</small>
      {onUndo ? <button type="button" className="btn btn-ghost btn-sm" onClick={onUndo}>Undo last update</button> : null}
      {answers.length ? (
        <details open>
          <summary>{resolved} of {answers.length} questions resolved</summary>
          <ul className="answers">
            {answers.map((a) => (
              <li key={a.question}>
                <strong className={a.answer ? 'resolved' : 'open'}>{a.answer ? 'Resolved' : 'Still open'}</strong>{' '}
                {a.question}
                {a.answer ? <blockquote>Client: “{a.answer}”</blockquote> : null}
              </li>
            ))}
          </ul>
        </details>
      ) : null}
      {changes ? (
        <div role="status" className="changes">
          <strong>What changed</strong>
          <ul>
            {[['Now confirmed', changes.resolved], ['Newly added', changes.added], ['No longer confirmed', changes.removed],
              ['New checklist tasks', changes.tasks], ['Checklist tasks removed', changes.dropped], ['Brief sections updated', changes.sections]]
              .filter(([, items]) => items.length)
              .map(([label, items]) => <li key={label}>{label}: <mark>{items.join(', ')}</mark></li>)}
            {Object.values(changes).every((v) => !v.length) ? <li>Nothing changed.</li> : null}
          </ul>
        </div>
      ) : null}
      {messages.length > 1 && (history.length || values.length) ? (
        <details open>
          <summary>Requirement history</summary>
          <ul>
            {values.map((v) => (
              <li key={v.name}>
                <b>{v.name}</b>: {v.steps.map((s) => `${s.value} (message ${s.at})`).join(' → ')}
              </li>
            ))}
            {history.map((h) => (
              <li key={h.name}>
                <b>{h.name}</b>: {h.events.map((e) => `${e.kind} in message ${e.at}`).join(' → ')}
              </li>
            ))}
          </ul>
        </details>
      ) : null}
      {messages.length > 1 ? (
        <details open={flagged.length > 0}>
          <summary>Thread timeline: {messages.length} messages, {flagged.length} flagged</summary>
          <ol>
            {messages.map((m, i) => (
              <li key={i}>
                <b>{m.sender}</b>{m.time ? ` ${m.time}` : ''}: {m.text.trim()}
                {m.requirements.length ? <div>Requirements here: {m.requirements.join(', ')}</div> : null}
                {m.late ? <div><mark>Possible late scope change</mark></div> : null}
                {m.conflictsWith ? <div><mark>May conflict with message {m.conflictsWith}</mark></div> : null}
                {m.conflicts.map((t) => <div key={t}><mark>{t}</mark></div>)}
              </li>
            ))}
          </ol>
        </details>
      ) : null}
    </section>
  );
}
