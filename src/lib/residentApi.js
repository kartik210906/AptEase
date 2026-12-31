import { readSession, refreshAccessToken } from './authApi.js';

const API_BASE = import.meta.env.VITE_API_BASE_URL || `${window.location.protocol}//${window.location.hostname}:8000`;

async function send(path, options = {}, token = readSession()?.token) {
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method: options.method || 'GET',
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      ...(options.body === undefined ? {} : { body: JSON.stringify(options.body) }),
    });
  } catch {
    throw new Error('The AptEase API is offline. Local browser storage is being used as a fallback.');
  }
  let payload = await response.json().catch(() => ({}));
  if (response.status === 401 && token) {
    const freshToken = await refreshAccessToken();
    if (freshToken) {
      response = await fetch(`${API_BASE}${path}`, {
        method: options.method || 'GET', credentials: 'include',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${freshToken}` },
        ...(options.body === undefined ? {} : { body: JSON.stringify(options.body) }),
      });
      payload = await response.json().catch(() => ({}));
    }
  }
  if (!response.ok) throw new Error(typeof payload.detail === 'string' ? payload.detail : 'The AptEase API could not save resident data.');
  return payload;
}

export function getResidentState(module) {
  return send(`/api/resident/state/${encodeURIComponent(module)}`);
}

export function saveResidentState(module, value) {
  return send(`/api/resident/state/${encodeURIComponent(module)}`, { method: 'PUT', body: { value } });
}
