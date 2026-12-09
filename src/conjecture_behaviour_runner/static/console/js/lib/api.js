// The console's one way to the server (ADR 0001): every request goes through here. A response of
// 401 means the session ended, and the page goes to sign in. Anything else that is not a JSON
// answer becomes an ApiError the caller can show; nothing fails silently.

export class ApiError extends Error {
  /**
   * @param {string} message
   * @param {number} status  the HTTP status, or 0 when the server could not be reached
   * @param {unknown} [body] the parsed answer, when there was one
   */
  constructor(message, status, body) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.body = body;
  }
}

/**
 * @param {string} path
 * @param {RequestInit} [init]
 * @returns {Promise<any>}
 */
async function request(path, init) {
  let r;
  try {
    r = await fetch(path, { credentials: 'same-origin', ...init });
  } catch (e) {
    throw new ApiError('The console could not reach its server.', 0);
  }
  if (r.status === 401) {
    location.href = '/login';
    throw new ApiError('Signed out.', 401);
  }
  let body = null;
  try {
    body = await r.json();
  } catch (e) {
    throw new ApiError('The server did not answer with data (' + r.status + ').', r.status);
  }
  if (!r.ok) {
    const msg = body && typeof body === 'object' && 'error' in body ? String(body.error) : 'The request failed (' + r.status + ').';
    throw new ApiError(msg, r.status, body);
  }
  return body;
}

/**
 * Read a JSON resource.
 * @param {string} path
 * @returns {Promise<any>}
 */
export function getJson(path) {
  return request(path);
}

/**
 * Send a JSON body and read the JSON answer.
 * @param {string} path
 * @param {unknown} body
 * @returns {Promise<any>}
 */
export function postJson(path, body) {
  return request(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
}
