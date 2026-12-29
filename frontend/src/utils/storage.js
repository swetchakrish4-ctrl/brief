const STORAGE_KEY = 'briefready.v1';

function isObject(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

export function loadSession() {
  if (typeof window === 'undefined') return null;
  try {
    const raw = window.sessionStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (!isObject(parsed)) return null;
    const analysis = isObject(parsed.analysis) ? parsed.analysis : null;
    return {
      requestText: typeof parsed.requestText === 'string' ? parsed.requestText : '',
      analysis,
      brief: isObject(parsed.brief) ? parsed.brief : null,
      checklist: analysis && Array.isArray(parsed.checklist) ? parsed.checklist : [],
      questions: analysis && Array.isArray(parsed.questions) ? parsed.questions : [],
    };
  } catch {
    return null;
  }
}

export function saveSession(session) {
  if (typeof window === 'undefined') return;
  try {
    window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(session));
  } catch {
    // Storage can be unavailable (private mode or quota). The app still works in memory.
  }
}

export function clearSession() {
  if (typeof window === 'undefined') return;
  try {
    window.sessionStorage.removeItem(STORAGE_KEY);
  } catch {
    // Ignore storage errors.
  }
}
