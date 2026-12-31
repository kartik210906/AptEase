import { readSession, refreshAccessToken } from './authApi.js';

const API_BASE = import.meta.env.VITE_API_BASE_URL || `${window.location.protocol}//${window.location.hostname}:8000`;

async function request(path, { method = 'GET', body, file } = {}) {
  let token = readSession()?.token;
  const send = () => fetch(`${API_BASE}${path}`, {
    method,
    credentials: 'include',
    headers: {
      ...(file ? {} : body !== undefined ? { 'Content-Type': 'application/json' } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    ...(file ? { body: file } : body !== undefined ? { body: JSON.stringify(body) } : {}),
  });
  let response;
  try { response = await send(); } catch { throw new Error('Can’t reach the AptEase API. Start the backend and try again.'); }
  if (response.status === 401 && token) {
    token = await refreshAccessToken();
    if (token) response = await send();
  }
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    const detail = payload.detail;
    throw new Error(typeof detail === 'string' ? detail : Array.isArray(detail) ? detail.map(item => item.msg).join(' · ') : 'We couldn’t complete that complaint request.');
  }
  if (response.status === 204) return null;
  return response;
}

async function json(path, options) {
  const response = await request(path, options);
  return response.json();
}

export const getComplaintCategories = () => json('/api/complaints/categories');
export const getMyComplaintFlats = () => json('/api/residents/me/flats');
export const getComplaints = params => {
  const query = new URLSearchParams(Object.entries(params || {}).filter(([, value]) => value !== undefined && value !== ''));
  return json(`/api/complaints${query.size ? `?${query}` : ''}`);
};
export const getComplaint = id => json(`/api/complaints/${id}`);
export const createComplaint = values => json('/api/complaints', { method: 'POST', body: values });
export const addComplaintComment = (id, body) => json(`/api/complaints/${id}/comments`, { method: 'POST', body: { body } });
export const addComplaintProgress = (id, body) => json(`/api/complaints/${id}/updates`, { method: 'POST', body: { body } });
export const assignComplaint = (id, values) => json(`/api/complaints/${id}/assign`, { method: 'POST', body: values });
export const setComplaintPriority = (id, priority) => json(`/api/complaints/${id}/priority`, { method: 'PATCH', body: { priority } });
export const setComplaintStatus = (id, values) => json(`/api/complaints/${id}/status`, { method: 'PATCH', body: values });
export const resolveComplaint = (id, summary) => json(`/api/complaints/${id}/resolve`, { method: 'POST', body: { summary } });
export const acceptComplaintResolution = id => json(`/api/complaints/${id}/resolution/accept`, { method: 'POST' });
export const reopenComplaint = (id, reason) => json(`/api/complaints/${id}/reopen`, { method: 'POST', body: { reason } });
export const submitComplaintFeedback = (id, values) => json(`/api/complaints/${id}/feedback`, { method: 'POST', body: values });
export const getComplaintStats = () => json('/api/complaints/stats');

export function uploadComplaintAttachment(id, pickedFile) {
  const body = new FormData();
  body.append('file', pickedFile);
  return json(`/api/complaints/${id}/attachments`, { method: 'POST', file: body });
}

export async function getComplaintAttachment(id) {
  const response = await request(`/api/complaints/attachments/${id}/content`);
  return response.blob();
}
