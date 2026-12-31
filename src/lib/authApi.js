const API_BASE = import.meta.env.VITE_API_BASE_URL || `${window.location.protocol}//${window.location.hostname}:8000`;
const SESSION_KEY = 'ae_auth_session';

function readStoredSession() {
  try { return JSON.parse(localStorage.getItem(SESSION_KEY) || 'null'); } catch { return null; }
}

function writeStoredSession(session) {
  if (!session?.token) localStorage.removeItem(SESSION_KEY);
  else localStorage.setItem(SESSION_KEY, JSON.stringify({ token: session.token, user: session.user }));
}

async function rawRequest(path, { method = 'POST', body, token } = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      credentials: 'include',
      headers: {
        ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
    });
  } catch {
    throw new Error('Can’t reach the AptEase API. Start the backend and try again.');
  }
  if (response.status === 204) return null;
  const payload = await response.json().catch(() => ({}));
  return { response, payload };
}

async function request(path, options = {}) {
  const session = readStoredSession();
  const token = options.auth === false ? options.token : options.token ?? session?.token;
  let result = await rawRequest(path, { ...options, token });
  if (result.response.status === 401 && token && path !== '/api/auth/refresh' && path !== '/api/auth/logout') {
    const freshToken = await refreshAccessToken();
    if (freshToken) result = await rawRequest(path, { ...options, token: freshToken });
  }
  if (!result) return null;
  if (!result.response.ok) {
    const detail = result.payload.detail;
    throw new Error(typeof detail === 'string' ? detail : 'We couldn’t complete that request. Check your details and try again.');
  }
  return result.payload;
}

export async function refreshAccessToken() {
  const refreshed = await rawRequest('/api/auth/refresh');
  if (!refreshed?.response.ok) {
    writeStoredSession(null);
    return null;
  }
  writeStoredSession({ token: refreshed.payload.access_token, user: refreshed.payload.user });
  return refreshed.payload.access_token;
}

export const loginAccount = values => request('/api/auth/login', { body: values, auth: false });
export const registerAccount = values => request('/api/auth/register', { body: values, auth: false });
export const getCurrentUser = token => request('/api/auth/me', { method: 'GET', ...(token ? { token } : {}) });
export const requestPasswordReset = email => request('/api/auth/forgot-password', { body: { email }, auth: false });
export const resetPassword = (token, password) => request('/api/auth/reset-password', { body: { token, password }, auth: false });

export function saveSession(session) {
  writeStoredSession({ token: session.access_token || session.token, user: session.user });
}

export function readSession() {
  return readStoredSession();
}

export async function logoutAccount() {
  const session = readStoredSession();
  try {
    await rawRequest('/api/auth/logout', { token: session?.token });
  } finally {
    writeStoredSession(null);
  }
}
