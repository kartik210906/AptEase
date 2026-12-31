import { useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ArrowLeft, ArrowRight, Check, CircleAlert, Clock3, Search, ShieldCheck } from 'lucide-react';
import BrandMark from '../../../components/BrandMark.jsx';
import { planById } from '../data/plans.js';
import { getApplication, readDraft, statusDescriptions, statusOrder, updateApplication } from '../services/applicationStore.js';

function formatDate(value) {
  return new Date(value).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' });
}

export default function ApplicationStatus() {
  const [params, setParams] = useSearchParams();
  const [query, setQuery] = useState(params.get('ref') || '');
  const [application, setApplication] = useState(() => params.get('ref') ? getApplication(params.get('ref')) : null);
  const [searched, setSearched] = useState(Boolean(params.get('ref')));
  const [editingInfo, setEditingInfo] = useState(false);
  const [editData, setEditData] = useState(null);
  const [additionalMessage, setAdditionalMessage] = useState('');
  const [error, setError] = useState('');
  const localDraft = useMemo(() => readDraft(), []);
  const hasDraft = Boolean(localDraft.society?.name || localDraft.contact?.name);
  const plan = application ? planById(application.data.plan.id) : null;

  const search = event => {
    event.preventDefault();
    const reference = query.trim();
    setParams(reference ? { ref: reference } : {});
    setApplication(reference ? getApplication(reference) : null);
    setSearched(Boolean(reference));
    setEditingInfo(false);
    setError('');
  };
  const beginInfoEdit = () => {
    setEditData(structuredClone(application.data));
    setEditingInfo(true);
    setAdditionalMessage('');
  };
  const saveInfo = event => {
    event.preventDefault();
    if (!editData.society.name.trim() || !editData.contact.name.trim() || !/^\S+@\S+\.\S+$/.test(editData.contact.email)) {
      setError('Society name, representative name and a valid contact email are required.');
      return;
    }
    const updated = updateApplication(application.id, {
      data: editData,
      status: 'Submitted',
      additionalInformationRequest: '',
      note: additionalMessage.trim() || 'Updated registration information submitted for demonstration review.',
    });
    setApplication(updated);
    setEditingInfo(false);
    setError('');
  };

  return <main className="application-status-page">
    <header className="standalone-header"><Link to="/" className="wordmark"><BrandMark size={29} /><span>Apt<span>Ease</span></span></Link><Link className="back-link" to="/"><ArrowLeft size={15} /> Back to AptEase</Link></header>
    <section className="status-page-content"><div className="status-page-intro"><span className="reg-kicker">SOCIETY ONBOARDING · DEMONSTRATION</span><h1>Application status</h1><p>Look up a locally saved demo registration using its reference ID.</p></div>
      <form className="status-search-form" onSubmit={search}><label htmlFor="application-reference-search">Application reference</label><div><Search size={17} /><input id="application-reference-search" value={query} onChange={event => setQuery(event.target.value)} placeholder="e.g. APT-2026-001" autoComplete="off" /><button type="submit" className="reg-continue">Search <ArrowRight size={15} /></button></div><small>Demo applications are stored only in this browser.</small></form>

      {searched && !application && <div className="status-empty-result"><CircleAlert size={17} /><div><strong>No demo application found</strong><p>Check the reference ID and search again in the browser where the application was submitted.</p></div></div>}
      {!searched && hasDraft && <div className="status-draft-card"><span className="status-draft-icon"><Clock3 size={16} /></span><div><span className="status-state-tag draft-tag">DRAFT</span><h2>{localDraft.society.name || 'Untitled society registration'}</h2><p>{statusDescriptions.Draft}</p><Link to="/register-society">Resume registration <ArrowRight size={14} /></Link></div></div>}

      {application && <article className="status-application-card">
        <div className="status-app-top"><div><span className="reg-kicker">DEMO APPLICATION · {application.id}</span><h2>{application.data.society.name}</h2><p>{application.data.society.city}, {application.data.society.state} <i>·</i> {plan.name}</p></div><span className={`status-state-tag state-${application.status.toLowerCase().replaceAll(' ', '-')}`}>{application.status}</span></div>
        <div className="status-current-description"><span className="status-current-icon">{application.status === 'Approved' ? <Check size={16} /> : application.status === 'Additional Information Required' ? <CircleAlert size={16} /> : <Clock3 size={16} />}</span><p>{statusDescriptions[application.status]}</p></div>
        <div className="status-timeline"><h3>Application timeline</h3>{application.history.map((event, index) => <div className="status-timeline-item" key={`${event.status}-${event.at}-${index}`}><span className={`status-timeline-marker ${index === application.history.length - 1 ? 'latest' : ''}`}>{index === application.history.length - 1 ? <span /> : <Check size={11} />}</span><div><div className="status-event-heading"><strong>{event.status}</strong><time>{formatDate(event.at)}</time></div><p>{event.note || statusDescriptions[event.status]}</p></div></div>)}
          <div className="status-prototype-next"><span className="timeline-next-marker" /><div><strong>Next status depends on demo review</strong><p>{statusOrder.filter(status => status !== 'Draft' && status !== application.status).slice(0, 3).join(' · ')}</p></div></div>
        </div>

        {application.status === 'Additional Information Required' && <section className="additional-info-request"><span className="reg-kicker">REVIEWER REQUEST</span><h3>More information is needed</h3><p>{application.additionalInformationRequest || 'Please review the society details and provide the requested information.'}</p>{!editingInfo ? <button type="button" className="reg-continue" onClick={beginInfoEdit}>Update registration details <ArrowRight size={14} /></button> : <form className="additional-info-form" onSubmit={saveInfo}><div className="reg-form-grid reg-form-grid-two"><label className="reg-field"><span className="reg-field-label">Society name</span><input value={editData.society.name} onChange={event => setEditData({ ...editData, society: { ...editData.society, name: event.target.value } })} /></label><label className="reg-field"><span className="reg-field-label">Representative</span><input value={editData.contact.name} onChange={event => setEditData({ ...editData, contact: { ...editData.contact, name: event.target.value } })} /></label><label className="reg-field"><span className="reg-field-label">Contact email</span><input type="email" value={editData.contact.email} onChange={event => setEditData({ ...editData, contact: { ...editData.contact, email: event.target.value } })} /></label><label className="reg-field"><span className="reg-field-label">Website</span><input value={editData.society.website} onChange={event => setEditData({ ...editData, society: { ...editData.society, website: event.target.value } })} /></label></div><label className="reg-field"><span className="reg-field-label">Response to reviewer</span><textarea rows="3" value={additionalMessage} onChange={event => setAdditionalMessage(event.target.value)} placeholder="Add a note with your updated details" /></label>{error && <p className="reg-global-error" role="alert">{error}</p>}<div className="additional-form-actions"><button className="reg-back-button" type="button" onClick={() => setEditingInfo(false)}>Cancel</button><button className="reg-continue" type="submit">Save update <ArrowRight size={14} /></button></div></form>}</section>}
        <div className="status-demo-note"><ShieldCheck size={14} /><span>All statuses are simulated locally. This does not represent a real application review or society activation.</span></div>
      </article>}
    </section>
  </main>;
}
