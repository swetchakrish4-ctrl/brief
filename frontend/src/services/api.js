const RAW_BASE = import.meta?.env?.VITE_API_BASE_URL ?? '';
const RAW_BASE_TRIM = typeof RAW_BASE === 'string' ? RAW_BASE.trim().replace(/\/+$/, '') : '';

// When the env var is unset or empty, use relative paths so the frontend
// calls the FastAPI backend on the same origin (e.g. Hugging Face Spaces,
// Docker, or any single-origin deploy). Set VITE_API_BASE_URL for a
// separate backend, for example http://localhost:8000 in local development.
const API_BASE_URL = RAW_BASE_TRIM;

const DEFAULT_TIMEOUT_MS = 70000;

export class ApiError extends Error {
  constructor(message, { code = 'api_error', status = 0 } = {}) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
  }
}

function fallbackMessageForStatus(status) {
  if (status === 429) {
    return 'The AI service is busy right now. Please wait a moment and try again.';
  }
  if (status === 503) {
    return 'The AI service is not configured on the server. Please try again later.';
  }
  if (status === 504) {
    return 'The AI service took too long to respond. Please try again.';
  }
  if (status === 422) {
    return 'Please check your request and try again.';
  }
  if (status >= 500) {
    return 'The server could not complete the request. Please try again.';
  }
  return 'Something went wrong. Please try again.';
}

async function request(path, { method = 'GET', body, timeoutMs = DEFAULT_TIMEOUT_MS } = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  let response;

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers: body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
      body: body !== undefined ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    });
  } catch (error) {
    clearTimeout(timer);
    if (error?.name === 'AbortError') {
      throw new ApiError('The request took too long to complete. Please try again.', {
        code: 'timeout',
      });
    }
    throw new ApiError(
      'Could not reach the BriefReady server. Check your connection and try again.',
      { code: 'network_error' },
    );
  }
  clearTimeout(timer);

  let payload = null;
  const rawText = await response.text();
  if (rawText) {
    try {
      payload = JSON.parse(rawText);
    } catch {
      payload = null;
    }
  }

  if (!response.ok) {
    const detail = payload?.detail;
    let message = '';
    let code = 'http_error';
    if (detail && typeof detail === 'object' && !Array.isArray(detail)) {
      message = typeof detail.message === 'string' ? detail.message : '';
      code = typeof detail.code === 'string' ? detail.code : code;
    } else if (typeof detail === 'string') {
      message = detail;
    } else if (Array.isArray(detail) && detail[0]?.msg) {
      message = detail[0].msg;
      code = 'validation_error';
    }
    throw new ApiError(message || fallbackMessageForStatus(response.status), {
      code,
      status: response.status,
    });
  }

  if (!payload || typeof payload !== 'object') {
    throw new ApiError('The server returned an unexpected response. Please try again.', {
      code: 'invalid_response',
      status: response.status,
    });
  }
  return payload;
}

export function analyzeRequest(requestText) {
  return request('/api/analyze', {
    method: 'POST',
    body: { request_text: requestText },
  });
}

export function generateBrief({ analysis, instructions, currentBrief }) {
  const body = { analysis };
  if (instructions && instructions.trim()) body.instructions = instructions.trim();
  if (currentBrief) body.current_brief = currentBrief;
  return request('/api/generate-brief', { method: 'POST', body });
}

export function generateQuestions({ analysis, instructions, currentQuestions }) {
  const body = { analysis };
  if (instructions && instructions.trim()) body.instructions = instructions.trim();
  if (currentQuestions) body.current_questions = currentQuestions;
  return request('/api/generate-questions', { method: 'POST', body });
}

export function getApiBaseUrl() {
  return API_BASE_URL || window.location.origin;
}
