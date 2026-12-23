import { useEffect, useRef } from 'react';

export default function AutoTextarea({
  value,
  onChange,
  className = '',
  rows = 2,
  ...rest
}) {
  const ref = useRef(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = 'auto';
    el.style.height = `${Math.max(el.scrollHeight, 44)}px`;
  }, [value]);

  return (
    <textarea
      ref={ref}
      rows={rows}
      value={value}
      onChange={onChange}
      className={`auto-textarea ${className}`.trim()}
      {...rest}
    />
  );
}
