import { useEffect, useMemo, useState } from 'react';
import { Link, NavLink } from 'react-router-dom';
import { ArrowLeft, ArrowRight, Bell, CalendarDays, Check, ChevronRight, CircleHelp, ClipboardList, FileText, Home, LogOut, Plus, Search, ShieldCheck, Sparkles, UsersRound, Wallet, X, ImagePlus, Star } from 'lucide-react';
import BrandMark from '../components/BrandMark.jsx';
import '../resident-dashboard-refinement.css';
import '../complaint-management.css';
import { readSession } from '../lib/authApi.js';
import { acceptComplaintResolution, addComplaintComment, createComplaint, getComplaintCategories, getComplaints, getComplaintAttachment, getMyComplaintFlats, reopenComplaint, submitComplaintFeedback, uploadComplaintAttachment } from '../lib/complaintApi.js';

const moduleLinks = [['Complaints', ClipboardList, '/resident/complaints'], ['Visitors', ShieldCheck, '/resident/visitors'], ['Maintenance', Wallet, '/resident/maintenance'], ['Amenities', CalendarDays, '/resident/amenities'], ['Community', UsersRound, '/resident/community'], ['AptEase AI', Sparkles, '/resident/ai'], ['Documents', FileText, '/resident/documents']];
const statusLabel = status => ({ submitted: 'Submitted', under_review: 'Under review', assigned: 'Assigned', in_progress: 'In progress', resolved: 'Resolved', closed: 'Closed', reopened: 'Reopened' }[status] || status);
const shortDate = value => value ? new Date(value).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' }) : '—';

export default function ResidentComplaints() {
  const sessionUser = readSession()?.user || {};
  const [items, setItems] = useState([]);
  const [categories, setCategories] = useState([]);
  const [flats, setFlats] = useState([]);
  const [filter, setFilter] = useState('all');
  const [query, setQuery] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [selectedId, setSelectedId] = useState(null);
  const [form, setForm] = useState({ flat_id: '', category_id: '', title: '', description: '' });
  const [files, setFiles] = useState([]);
  const [message, setMessage] = useState('');
  const [reason, setReason] = useState('');
  const [rating, setRating] = useState(5);
  const [feedback, setFeedback] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const selected = items.find(item => item.id === selectedId);
  const society = flats[0]?.society?.name || sessionUser.societies?.[0]?.name || 'Your society';
  const visible = useMemo(() => items.filter(item => (filter === 'all' || item.status === filter) && `${item.complaint_number} ${item.title} ${item.category}`.toLowerCase().includes(query.toLowerCase())), [items, filter, query]);

  async function refreshList(preferredId) {
    const rows = await getComplaints();
    setItems(rows);
    if (preferredId && rows.some(row => row.id === preferredId)) setSelectedId(preferredId);
    else if (!selectedId && rows.length) setSelectedId(rows[0].id);
    else if (selectedId && !rows.some(row => row.id === selectedId)) setSelectedId(rows[0]?.id ?? null);
  }

  useEffect(() => {
    let active = true;
    Promise.all([getComplaints(), getComplaintCategories(), getMyComplaintFlats()])
      .then(([complaints, categoryRows, flatRows]) => {
        if (!active) return;
        setItems(complaints);
        setCategories(categoryRows);
        setFlats(flatRows);
        if (complaints.length) setSelectedId(complaints[0].id);
        if (flatRows.length && categoryRows.length) setForm(value => ({ ...value, flat_id: String(flatRows[0].flat.id), category_id: String(categoryRows[0].id) }));
      })
      .catch(err => { if (active) setError(err.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  async function submitComplaint(event) {
    event.preventDefault();
    setSaving(true); setError(''); setNotice('');
    try {
      const created = await createComplaint({ ...form, flat_id: Number(form.flat_id), category_id: Number(form.category_id) });
      for (const file of files) await uploadComplaintAttachment(created.id, file);
      setShowForm(false); setFiles([]); setNotice(`${created.complaint_number} was submitted to your society team.`);
      await refreshList(created.id);
      setForm(value => ({ ...value, title: '', description: '' }));
    } catch (err) { setError(err.message); }
    finally { setSaving(false); }
  }

  async function addNote(event) {
    event.preventDefault();
    if (!message.trim() || !selected) return;
    setSaving(true); setError('');
    try { await addComplaintComment(selected.id, message.trim()); setMessage(''); await refreshList(selected.id); }
    catch (err) { setError(err.message); }
    finally { setSaving(false); }
  }

  async function acceptResolution() {
    setSaving(true); setError('');
    try { await acceptComplaintResolution(selected.id); setNotice('Resolution accepted. You can leave feedback below.'); await refreshList(selected.id); }
    catch (err) { setError(err.message); }
    finally { setSaving(false); }
  }

  async function reopen(event) {
    event.preventDefault();
    setSaving(true); setError('');
    try { await reopenComplaint(selected.id, reason); setReason(''); setNotice('Complaint reopened and returned to the society team.'); await refreshList(selected.id); }
    catch (err) { setError(err.message); }
    finally { setSaving(false); }
  }

  async function sendFeedback(event) {
    event.preventDefault();
    setSaving(true); setError('');
    try { await submitComplaintFeedback(selected.id, { rating: Number(rating), comment: feedback.trim() || null }); setNotice('Thank you. Your resolution feedback was recorded.'); setFeedback(''); await refreshList(selected.id); }
    catch (err) { setError(err.message); }
    finally { setSaving(false); }
  }

  async function openAttachment(id) {
    try { const blob = await getComplaintAttachment(id); const url = URL.createObjectURL(blob); window.open(url, '_blank', 'noopener'); setTimeout(() => URL.revokeObjectURL(url), 60000); }
    catch (err) { setError(err.message); }
  }

  const activeCount = items.filter(item => !['closed', 'resolved'].includes(item.status)).length;
  const waitingCount = items.filter(item => ['submitted', 'under_review'].includes(item.status)).length;
  const resolvedCount = items.filter(item => ['resolved', 'closed'].includes(item.status)).length;
  const userName = sessionUser.name || 'Resident';

  return <div className="resident-shell complaint-route-shell">
    <aside className="resident-sidebar">
      <Link to="/" className="wordmark resident-brand"><BrandMark size={30} /><span>Apt<span>Ease</span></span></Link>
      <div className="resident-society"><span className="society-avatar"><Home size={15} /></span><span><strong>{society}</strong><small>{flats[0]?.flat?.unit_number || 'Resident account'}</small></span></div>
      <div className="resident-nav-label">YOUR HOME</div>
      <nav className="resident-nav" aria-label="Resident portal modules">
        <NavLink end to="/resident" className={({ isActive }) => `resident-nav-item ${isActive ? 'active' : ''}`}><Home size={16} /><span>Dashboard</span></NavLink>
        {moduleLinks.map(([label, Icon, href]) => <NavLink key={label} to={href} className={({ isActive }) => `resident-nav-item ${isActive ? 'active' : ''}`}><Icon size={16} /><span>{label}</span></NavLink>)}
      </nav>
      <div className="resident-sidebar-bottom"><div className="resident-help"><CircleHelp size={16} /><span>Need a hand?<small>Community support</small></span><ChevronRight size={14} /></div><Link to="/" className="resident-signout"><LogOut size={15} /> Back to AptEase</Link></div>
    </aside>
    <main className="resident-main">
      <header className="resident-topbar"><div><span className="portal-kicker">RESIDENT PORTAL <span className="demo-pill">API CONNECTED</span></span><p>{society}</p></div><div className="resident-top-actions"><button className="resident-icon-button" aria-label="Notifications"><Bell size={17} /></button><div className="resident-profile"><span className="resident-avatar">{userName.split(/\s+/).map(part => part[0]).slice(0, 2).join('')}</span><span><strong>{userName}</strong><small>Resident</small></span></div></div></header>
      <div className="resident-content complaint-content">
        <Link className="complaint-back-link" to="/resident"><ArrowLeft size={14} /> Resident dashboard</Link>
        <section className="complaint-page-heading"><div><span className="resident-date">RESIDENT SERVICES</span><h1>Complaint management</h1><p>Raise a request and follow its progress with your society team.</p></div><button type="button" className="resident-primary-action" onClick={() => { setSelectedId(null); setShowForm(true); setError(''); }} disabled={!flats.length}><Plus size={16} /> New complaint</button></section>
        <section className="complaint-overview" aria-label="Complaint overview"><div><span>Open requests</span><strong>{activeCount}</strong></div><div><span>Awaiting review</span><strong>{waitingCount}</strong></div><div><span>Resolved</span><strong>{resolvedCount}</strong></div></section>
        {error && <p className="complaint-alert error" role="alert">{error}</p>}{notice && <p className="complaint-alert success" role="status">{notice}</p>}
        {!loading && !flats.length && <p className="complaint-alert">No active flat membership is linked to this account. Ask your society administrator to add your resident profile before submitting a complaint.</p>}
        <section className="complaint-workspace">
          <div className="complaint-list-panel"><div className="complaint-list-heading"><div><h2>Your complaints</h2><p>{loading ? 'Loading your requests…' : `${items.length} request${items.length === 1 ? '' : 's'} · Stored in AptEase`}</p></div></div>
            <label className="complaint-search"><Search size={15} /><input value={query} onChange={event => setQuery(event.target.value)} placeholder="Search complaints" aria-label="Search complaints" /></label>
            <div className="complaint-filter-row" role="group" aria-label="Filter complaints">{[['all', 'All'], ['submitted', 'Submitted'], ['under_review', 'Under review'], ['assigned', 'Assigned'], ['in_progress', 'In progress'], ['resolved', 'Resolved'], ['closed', 'Closed'], ['reopened', 'Reopened']].map(([value, label]) => <button key={value} type="button" className={filter === value ? 'active' : ''} onClick={() => setFilter(value)}>{label}</button>)}</div>
            <div className="complaint-list">{visible.map(item => <button type="button" key={item.id} onClick={() => { setShowForm(false); setSelectedId(item.id); }} className={`complaint-list-item ${selectedId === item.id ? 'selected' : ''}`}><span className="complaint-list-icon"><ClipboardList size={16} /></span><span className="complaint-list-copy"><strong>{item.title}</strong><small>{item.complaint_number} · {item.category} · {shortDate(item.updated_at)}</small></span><span className={`complaint-state state-${item.status}`}>{statusLabel(item.status)}</span><ChevronRight size={15} /></button>)}{!loading && visible.length === 0 && <p className="complaint-empty">No complaints match this filter.</p>}</div>
          </div>
          <div className="complaint-detail-panel">
            {showForm ? <form className="complaint-form" onSubmit={submitComplaint}>
              <div className="complaint-detail-heading"><div><span className="resident-date">NEW REQUEST</span><h2>Tell us what needs attention</h2></div><button className="complaint-close" type="button" aria-label="Close form" onClick={() => setShowForm(false)}><X size={17} /></button></div>
              <label>Flat<select required value={form.flat_id} onChange={event => setForm({ ...form, flat_id: event.target.value })}>{flats.map(item => <option key={item.flat.id} value={item.flat.id}>{item.society.name} · {item.flat.unit_number}</option>)}</select></label>
              <label>Complaint title<input required minLength={4} maxLength={120} value={form.title} onChange={event => setForm({ ...form, title: event.target.value })} placeholder="e.g. Light not working in corridor" /></label>
              <label>Category<select required value={form.category_id} onChange={event => setForm({ ...form, category_id: event.target.value })}>{categories.map(category => <option key={category.id} value={category.id}>{category.name}</option>)}</select></label>
              <label>Description<textarea required minLength={10} rows="4" maxLength={5000} value={form.description} onChange={event => setForm({ ...form, description: event.target.value })} placeholder="Add details that will help your society team respond." /></label>
              <label className="complaint-file-picker"><span><ImagePlus size={14} /> Attach images (JPEG, PNG, WebP or GIF; up to 5 MB each)</span><input type="file" accept="image/jpeg,image/png,image/webp,image/gif" multiple onChange={event => setFiles(Array.from(event.target.files || []))} /></label>
              {files.length > 0 && <small className="complaint-local-note">{files.map(file => file.name).join(' · ')}</small>}
              <div className="complaint-form-actions"><button type="button" className="complaint-secondary-button" onClick={() => setShowForm(false)}>Cancel</button><button type="submit" className="resident-primary-action" disabled={saving}><Plus size={15} /> {saving ? 'Submitting…' : 'Submit complaint'}</button></div>
            </form>
              : selected ? <>
                <div className="complaint-detail-heading"><div><span className="resident-date">{selected.complaint_number} · {selected.category}</span><h2>{selected.title}</h2></div><span className={`complaint-state state-${selected.status}`}>{statusLabel(selected.status)}</span></div>
                <p className="complaint-detail-description">{selected.description}</p>
                <dl className="complaint-detail-meta"><div><dt>Flat</dt><dd>{selected.flat_label}</dd></div><div><dt>Priority</dt><dd>{selected.priority}</dd></div><div><dt>Assigned staff</dt><dd>{selected.assigned_staff_name || 'Not assigned'}</dd></div></dl>
                {selected.attachments.length > 0 && <div className="complaint-attachments"><h3>Images</h3>{selected.attachments.map(item => <button type="button" key={item.id} onClick={() => openAttachment(item.id)}><ImagePlus size={14} /> {item.filename}</button>)}</div>}
                {selected.resolutions.filter(row => row.status !== 'reopened').slice(-1).map(resolution => <section className="complaint-resolution" key={resolution.id}><span className="resident-date">SOCIETY RESOLUTION</span><p>{resolution.summary}</p>{resolution.status === 'pending' && selected.status === 'resolved' && <div className="complaint-form-actions"><button type="button" className="complaint-secondary-button" disabled={saving} onClick={acceptResolution}><Check size={14} /> Accept resolution</button></div>}{resolution.feedback_rating && <small>Feedback recorded · {resolution.feedback_rating}/5</small>}</section>)}
                <h3 className="complaint-history-title">Request history</h3><ol className="complaint-history">{selected.updates.map(entry => <li key={entry.id}><span className="history-marker">{entry.kind === 'status' ? <Check size={12} /> : <span />}</span><div><strong>{entry.kind === 'status' ? statusLabel(entry.to_status) : entry.author_name}</strong><time>{shortDate(entry.created_at)}</time><p>{entry.body}</p></div></li>)}</ol>
                {selected.status === 'closed' && selected.resolutions.at(-1)?.feedback_rating == null && <form className="complaint-feedback" onSubmit={sendFeedback}><h3>Rate the resolution</h3><div className="complaint-rating" role="group" aria-label="Rating">{[1,2,3,4,5].map(value => <button type="button" key={value} className={value <= rating ? 'selected' : ''} onClick={() => setRating(value)} aria-label={`${value} stars`}><Star size={16} fill="currentColor" /></button>)}</div><label className="sr-only" htmlFor="complaint-feedback">Feedback</label><input id="complaint-feedback" value={feedback} maxLength={2000} onChange={event => setFeedback(event.target.value)} placeholder="Share feedback about the repair (optional)" /><button className="complaint-secondary-button" disabled={saving} type="submit">Submit feedback</button></form>}
                {['resolved', 'closed'].includes(selected.status) && <form className="complaint-note-form" onSubmit={reopen}><label htmlFor="reopen-reason">If the issue remains, explain why</label><div><input id="reopen-reason" value={reason} onChange={event => setReason(event.target.value)} placeholder="Describe what still needs attention" /><button type="submit" disabled={saving || reason.trim().length < 5} aria-label="Reopen complaint"><ArrowRight size={16} /></button></div></form>}
                {selected.status !== 'closed' && <form className="complaint-note-form" onSubmit={addNote}><label htmlFor="resident-note">Add information to this request</label><div><input id="resident-note" value={message} onChange={event => setMessage(event.target.value)} placeholder="Add a note for the society team" /><button type="submit" disabled={saving || !message.trim()} aria-label="Add note"><ArrowRight size={16} /></button></div></form>}
              </>
              : <div className="complaint-detail-empty"><ClipboardList size={24} /><h2>{loading ? 'Loading complaints' : 'Select a complaint'}</h2><p>Choose a request to see its details and update history, or submit a new complaint.</p><button type="button" className="resident-primary-action" disabled={!flats.length} onClick={() => setShowForm(true)}><Plus size={15} /> New complaint</button></div>}
          </div>
        </section>
        <footer className="resident-page-footer"><span>Complaint activity is stored in AptEase.</span><span>AptEase · Connected living</span></footer>
      </div>
    </main>
  </div>;
}
