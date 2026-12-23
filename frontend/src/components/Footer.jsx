import { ShieldCheck } from 'lucide-react';
import { AI_CONTENT_NOTICE, PRIVACY_NOTICE_FULL } from '../utils/constants';

export default function Footer() {
  return (
    <footer className="site-footer" id="privacy">
      <div className="container footer-inner">
        <div className="footer-brand">
          <strong>BriefReady</strong>
          <span>Clarify before you create.</span>
        </div>
        <div className="footer-notes">
          <p>
            <ShieldCheck size={15} aria-hidden="true" />
            <span>{PRIVACY_NOTICE_FULL}</span>
          </p>
          <p>{AI_CONTENT_NOTICE}</p>
        </div>
      </div>
    </footer>
  );
}
