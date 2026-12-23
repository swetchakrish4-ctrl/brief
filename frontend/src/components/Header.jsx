import { RotateCcw } from 'lucide-react';
import Logo from './Logo';

export default function Header({ landing = false, showNewRequest = false, onNewRequest }) {
  const scrollTop = () => {
    if (typeof window !== 'undefined') window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <header className="site-header">
      <div className="container header-inner">
        <Logo onClick={scrollTop} />
        {landing ? (
          <nav className="header-nav" aria-label="Primary">
            <a href="#how-it-works">How it works</a>
            <a href="#privacy">Privacy</a>
          </nav>
        ) : null}
        {showNewRequest ? (
          <button type="button" className="btn btn-secondary btn-sm" onClick={onNewRequest}>
            <RotateCcw size={15} aria-hidden="true" />
            New request
          </button>
        ) : null}
      </div>
    </header>
  );
}
