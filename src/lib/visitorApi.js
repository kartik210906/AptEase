import { readSession, refreshAccessToken } from './authApi.js';

const API_BASE = import.meta.env.VITE_API_BASE_URL || `${window.location.protocol}//${window.location.hostname}:8000`;

async function request(path, { method = 'GET', body } = {}) {
  let token = readSession()?.token;
  const send = () => fetch(`${API_BASE}${path}`, {
    method, credentials: 'include',
    headers: { ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}), ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
  });
  let response;
  try { response = await send(); } catch { throw new Error('Can’t reach the AptEase API. Start the backend and try again.'); }
  if (response.status === 401 && token) { token = await refreshAccessToken(); if (token) response = await send(); }
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    const detail = payload.detail;
    throw new Error(typeof detail === 'string' ? detail : Array.isArray(detail) ? detail.map(item => item.msg).join(' · ') : 'We couldn’t complete that visitor request.');
  }
  return response.status === 204 ? null : response.json();
}

const query = values => { const params = new URLSearchParams(Object.entries(values || {}).filter(([, value]) => value)); return params.size ? `?${params}` : ''; };
export const getMyVisitorFlats = () => request('/api/residents/me/flats');
export const getVisitorPasses = params => request(`/api/visitors/passes${query(params)}`);
export const createVisitorPass = body => request('/api/visitors/passes', { method: 'POST', body });
export const revokeVisitorPass = id => request(`/api/visitors/passes/${id}`, { method: 'DELETE' });
export const getVisitorAuthorizations = params => request(`/api/visitors/authorizations${query(params)}`);
export const createVisitorAuthorization = body => request('/api/visitors/authorizations', { method: 'POST', body });
export const revokeVisitorAuthorization = id => request(`/api/visitors/authorizations/${id}`, { method: 'DELETE' });
export const getVisitorRequests = params => request(`/api/visitors/requests${query(params)}`);
export const decideVisitorRequest = (id, body) => request(`/api/visitors/requests/${id}/decision`, { method: 'PATCH', body });
export const getVisitorEvents = params => request(`/api/visitors/events${query(params)}`);
export const getAdminVisitorFlats = societyId => request(`/api/societies/${societyId}/visitor-flats`);
export const createWalkinRequest = body => request('/api/visitors/requests', { method: 'POST', body });
export const verifyVisitor = body => request('/api/visitors/verify', { method: 'POST', body });
