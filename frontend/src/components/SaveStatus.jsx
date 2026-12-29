import { useEffect, useState } from 'react';

export default function SaveStatus({ watch, onClear }) {
  const [status, setStatus] = useState('');

  useEffect(() => {
    const timer = setTimeout(() => {
      let saved = false;
      try { saved = Boolean(window.sessionStorage.getItem('briefready.v1')); } catch { /* storage off */ }
      setStatus(saved ? `Saved in this tab at ${new Date().toLocaleTimeString()}` : 'Not saved: export your work');
    }, 600);
    return () => clearTimeout(timer);
  }, [watch]);

  return (
    <div className="container save-status">
      <span role="status">{status}</span>
      <button type="button" className="btn btn-ghost btn-sm" onClick={onClear}>Clear saved draft</button>
    </div>
  );
}
