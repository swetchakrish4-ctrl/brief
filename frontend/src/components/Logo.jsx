import { ClipboardCheck } from 'lucide-react';

export default function Logo({ onClick }) {
  return (
    <button
      type="button"
      className="brand"
      onClick={onClick}
      aria-label="BriefReady — back to top"
    >
      <span className="brand-mark" aria-hidden="true">
        <ClipboardCheck size={18} strokeWidth={2.2} />
      </span>
      <span className="brand-text">
        <span className="brand-name">BriefReady</span>
        <span className="brand-tagline">Clarify before you create.</span>
      </span>
    </button>
  );
}
