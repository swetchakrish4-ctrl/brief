import { MAX_REQUEST_CHARS, MIN_REQUEST_CHARS } from './constants';

/**
 * Validate client request text without sending invalid input to the backend.
 * Rules mirror the backend limits (based on trimmed text length).
 */
export function validateRequestText(text) {
  const trimmed = (text || '').trim();
  if (!trimmed) {
    return 'Please paste a client request before analysing.';
  }
  if (trimmed.length > MAX_REQUEST_CHARS) {
    return `The request is too long. The maximum is ${MAX_REQUEST_CHARS.toLocaleString('en-US')} characters.`;
  }
  if (trimmed.length < MIN_REQUEST_CHARS) {
    return `The request is too short. Please add more detail (at least ${MIN_REQUEST_CHARS} characters).`;
  }
  return '';
}
