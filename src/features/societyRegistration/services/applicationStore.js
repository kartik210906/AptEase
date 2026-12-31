const DRAFT_KEY = 'ae_society_registration_draft_v1';
const APPLICATIONS_KEY = 'ae_society_applications_v1';

export const freshDraft = () => ({
  society: {
    name: '', type: 'Cooperative Housing Society', address: '', city: '', state: '', pinCode: '', country: 'India',
    registrationNumber: '', establishedYear: '', website: '', description: '',
  },
  contact: { name: '', designation: 'Chairperson', email: '', mobile: '', alternate: '', communication: 'Email', otherDesignation: '' },
  structure: {
    buildings: [{ name: 'Building A', floors: 8, wings: 2, flatsPerFloor: 4 }],
    occupied: 51, vacant: 13, commercialUnits: 0,
  },
  facilities: [],
  customFacilities: [],
  plan: { id: 'free', billing: 'monthly' },
  confirmations: { terms: false, privacy: false, authorized: false },
});

export function readDraft() {
  try {
    const saved = JSON.parse(localStorage.getItem(DRAFT_KEY) || 'null');
    return saved ? { ...freshDraft(), ...saved } : freshDraft();
  } catch {
    return freshDraft();
  }
}

export function writeDraft(draft) {
  localStorage.setItem(DRAFT_KEY, JSON.stringify(draft));
}

export function listApplications() {
  try { return JSON.parse(localStorage.getItem(APPLICATIONS_KEY) || '[]'); }
  catch { return []; }
}

export function getApplication(id) {
  return listApplications().find(item => item.id.toLowerCase() === String(id || '').trim().toLowerCase()) || null;
}

export function submitApplication(draft) {
  const applications = listApplications();
  const year = new Date().getFullYear();
  const serial = String(applications.length + 1).padStart(3, '0');
  const now = new Date().toISOString();
  const application = {
    id: `APT-${year}-${serial}`,
    status: 'Submitted',
    submittedAt: now,
    updatedAt: now,
    data: structuredClone(draft),
    history: [{ status: 'Submitted', at: now, note: 'Registration submitted for AptEase demonstration review.' }],
    additionalInformationRequest: '',
    rejectionReason: '',
  };
  localStorage.setItem(APPLICATIONS_KEY, JSON.stringify([application, ...applications]));
  localStorage.removeItem(DRAFT_KEY);
  return application;
}

export function updateApplication(id, changes) {
  const applications = listApplications();
  const index = applications.findIndex(item => item.id.toLowerCase() === String(id || '').toLowerCase());
  if (index < 0) return null;
  const existing = applications[index];
  const nextStatus = changes.status || existing.status;
  const now = new Date().toISOString();
  const history = nextStatus !== existing.status || changes.note
    ? [...existing.history, { status: nextStatus, at: now, note: changes.note || '' }]
    : existing.history;
  const updated = { ...existing, ...changes, status: nextStatus, updatedAt: now, history };
  applications[index] = updated;
  localStorage.setItem(APPLICATIONS_KEY, JSON.stringify(applications));
  return updated;
}

export const statusDescriptions = {
  Draft: 'Your information is saved in this browser and has not been submitted.',
  Submitted: 'Your registration details were submitted in this demonstration and are waiting for review.',
  'Under Review': 'A demonstration reviewer is looking through the submitted society information.',
  'Additional Information Required': 'The reviewer has requested more information before continuing the demonstration review.',
  Approved: 'The demonstration review is complete. This does not activate a real society account.',
  Rejected: 'The demonstration review was declined. See the reviewer’s note for context.',
};

export const statusOrder = ['Draft', 'Submitted', 'Under Review', 'Additional Information Required', 'Approved', 'Rejected'];
