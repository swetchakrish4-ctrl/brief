import { AlertTriangle, Info, Sparkles } from 'lucide-react';

const ICONS = {
  info: Info,
  warning: AlertTriangle,
  ai: Sparkles,
};

export default function Notice({ variant = 'info', title, children, className = '' }) {
  const Icon = ICONS[variant] || Info;
  return (
    <div className={`notice notice-${variant} ${className}`.trim()} role="note">
      <Icon size={17} aria-hidden="true" className="notice-icon" />
      <div className="notice-body">
        {title ? <p className="notice-title">{title}</p> : null}
        {children ? <div className="notice-text">{children}</div> : null}
      </div>
    </div>
  );
}
