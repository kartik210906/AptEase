import { useCallback, useEffect, useState } from 'react';
import { Link, NavLink } from 'react-router-dom';
import { ArrowLeft, Bell, Building2, Check, ChevronRight, ClipboardList, ImagePlus, LogOut, RefreshCw, Search, ShieldCheck } from 'lucide-react';
import BrandMark from '../components/BrandMark.jsx';
import '../resident-dashboard-refinement.css';
import '../complaint-management.css';
import { readSession } from '../lib/authApi.js';
import { addComplaintProgress, assignComplaint, getComplaintAttachment, getComplaints, getComplaintStats, resolveComplaint, setComplaintPriority, setComplaintStatus, uploadComplaintAttachment } from '../lib/complaintApi.js';

const labels = { submitted: 'Submitted', under_review: 'Under review', assigned: 'Assigned', in_progress: 'In progress', resolved: 'Resolved', closed: 'Closed', reopened: 'Reopened' };
const formatDate = value => new Date(value).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' });

export default function AdminComplaints() {
  const sessionUser = readSession()?.user || {};
  const [items, setItems] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [stats, setStats] = useState(null);
  const [search, setSearch] = useState('');
  const [filter, setFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [staffName, setStaffName] = useState('');
  const [staffNote, setStaffNote] = useState('');
  const [progress, setProgress] = useState('');
  const [resolution, setResolution] = useState('');
  const selected = items.find(item => item.id === selectedId);
  const selectedOptions = selected ? {
    submitted: ['under_review', 'assigned', 'in_progress'], under_review: ['assigned', 'in_progress'], assigned: ['under_review', 'in_progress'],
    in_progress: ['assigned'], reopened: ['under_review', 'assigned', 'in_progress'], resolved: [], closed: [],
  }[selected.status] || [] : [];

  const load = useCallback(async id => {
    setLoading(true); setError('');
    try {
      const [rows, summary] = await Promise.all([
        getComplaints({ search, ...(filter !== 'all' ? { status_filter: filter } : {}) }), getComplaintStats(),
      ]);
      setItems(rows); setStats(summary);
      if (id && rows.some(row => row.id === id)) setSelectedId(id);
      else setSelectedId(rows[0]?.id ?? null);
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }, [filter, search]);

  useEffect(() => { const timer = setTimeout(() => load(null), 200); return () => clearTimeout(timer); }, [filter, search]);
  const run = async action => {
    if (!selected) return;
    setSaving(true); setError(''); setNotice('');
    try { await action(); setNotice('Complaint updated.'); await load(selected.id); }
    catch (err) { setError(err.message); }
    finally { setSaving(false); }
  };
  async function openAttachment(id) {
    try { const blob = await getComplaintAttachment(id); const url = URL.createObjectURL(blob); window.open(url, '_blank', 'noopener'); setTimeout(() => URL.revokeObjectURL(url), 60000); }
    catch (err) { setError(err.message); }
  }

  return <div className="resident-shell complaint-route-shell">
    <aside className="resident-sidebar">
      <Link to="/" className="wordmark resident-brand"><BrandMark size={30} /><span>Apt<span>Ease</span></span></Link>
      <div className="resident-society"><span className="society-avatar"><Building2 size={15} /></span><span><strong>{sessionUser.societies?.[0]?.name || 'Society administration'}</strong><small>Management portal</small></span></div>
      <div className="resident-nav-label">SOCIETY ADMIN</div>
      <nav className="resident-nav" aria-label="Society administration"><NavLink end to="/admin" className="resident-nav-item"><Building2 size={16} /><span>Admin overview</span></NavLink><NavLink to="/admin/complaints" className={({ isActive }) => `resident-nav-item ${isActive ? 'active' : ''}`}><ClipboardList size={16} /><span>Complaints</span></NavLink></nav>
      <div className="resident-sidebar-bottom"><div className="resident-help"><ShieldCheck size={16} /><span>Society workspace<small>Authorized admin access</small></span></div><Link to="/" className="resident-signout"><LogOut size={15} /> Back to AptEase</Link></div>
    </aside>
    <main className="resident-main">
      <header className="resident-topbar"><div><span className="portal-kicker">SOCIETY ADMIN <span className="demo-pill">API CONNECTED</span></span><p>{sessionUser.societies?.[0]?.name || 'Complaint operations'}</p></div><div className="resident-top-actions"><button className="resident-icon-button" aria-label="Refresh complaints" onClick={() => load()}><RefreshCw size={16} /></button><button className="resident-icon-button" aria-label="Notifications"><Bell size={17} /></button><div className="resident-profile"><span className="resident-avatar">{(sessionUser.name || 'Admin').split(/\s+/).map(part => part[0]).slice(0, 2).join('')}</span><span><strong>{sessionUser.name || 'Society Admin'}</strong><small>Society administrator</small></span></div></div></header>
      <div className="resident-content complaint-content">
        <Link className="complaint-back-link" to="/admin"><ArrowLeft size={14} /> Admin overview</Link>
        <section className="complaint-page-heading"><div><span className="resident-date">SOCIETY OPERATIONS</span><h1>Complaint management</h1><p>Review resident requests, coordinate assignments and record resolutions.</p></div></section>
        {stats && <section className="complaint-overview" aria-label="Complaint statistics"><div><span>Open</span><strong>{stats.submitted + stats.under_review + stats.assigned + stats.in_progress + stats.reopened}</strong></div><div><span>Urgent open</span><strong>{stats.urgent_open}</strong></div><div><span>Resolved / closed</span><strong>{stats.resolved + stats.closed}</strong></div></section>}
        {error && <p className="complaint-alert error" role="alert">{error}</p>}{notice && <p className="complaint-alert success" role="status">{notice}</p>}
        <section className="complaint-workspace admin-complaint-workspace">
          <div className="complaint-list-panel"><div className="complaint-list-heading"><div><h2>Society requests</h2><p>{loading ? 'Loading complaints…' : `${items.length} matching request${items.length === 1 ? '' : 's'}`}</p></div></div>
            <label className="complaint-search"><Search size={15} /><input value={search} onChange={event => setSearch(event.target.value)} onKeyDown={event => { if (event.key === 'Enter') load(null); }} placeholder="Search requests or residents" aria-label="Search complaints" /></label>
            <div className="complaint-filter-row">{[['all','All'],['submitted','Submitted'],['under_review','Review'],['assigned','Assigned'],['in_progress','In progress'],['resolved','Resolved'],['reopened','Reopened'],['closed','Closed']].map(([value, label]) => <button type="button" key={value} className={filter === value ? 'active' : ''} onClick={() => setFilter(value)}>{label}</button>)}</div>
            <div className="complaint-list">{items.map(item => <button type="button" key={item.id} onClick={() => setSelectedId(item.id)} className={`complaint-list-item ${selectedId === item.id ? 'selected' : ''}`}><span className="complaint-list-icon"><ClipboardList size={16} /></span><span className="complaint-list-copy"><strong>{item.title}</strong><small>{item.complaint_number} · {item.resident_name} · {item.flat_label}</small></span><span className={`complaint-state state-${item.status}`}>{labels[item.status]}</span><ChevronRight size={15} /></button>)}{!loading && !items.length && <p className="complaint-empty">No complaints match this filter.</p>}</div>
          </div>
          <div className="complaint-detail-panel">
            {selected ? <>
              <div className="complaint-detail-heading"><div><span className="resident-date">{selected.complaint_number} · {selected.category}</span><h2>{selected.title}</h2></div><span className={`complaint-state state-${selected.status}`}>{labels[selected.status]}</span></div>
              <p className="complaint-detail-description">{selected.description}</p>
              <dl className="complaint-detail-meta"><div><dt>Resident</dt><dd>{selected.resident_name}</dd></div><div><dt>Flat</dt><dd>{selected.flat_label}</dd></div><div><dt>Received</dt><dd>{formatDate(selected.created_at)}</dd></div></dl>
              <div className="complaint-admin-controls">
                <label>Priority<select value={selected.priority} disabled={saving} onChange={event => run(() => setComplaintPriority(selected.id, event.target.value))}>{['low','normal','high','urgent'].map(value => <option value={value} key={value}>{value[0].toUpperCase() + value.slice(1)}</option>)}</select></label>
                <label>Update status<select value="" disabled={saving || !selectedOptions.length} onChange={event => event.target.value && run(() => setComplaintStatus(selected.id, { status: event.target.value }))}><option value="">{selectedOptions.length ? 'Choose status' : 'No status changes available'}</option>{selectedOptions.map(value => <option key={value} value={value}>{labels[value]}</option>)}</select></label>
                <form onSubmit={event => { event.preventDefault(); if (!staffName.trim()) return; run(async () => { await assignComplaint(selected.id, { assigned_staff_name: staffName.trim(), note: staffNote.trim() || null }); setStaffNote(''); }); }}><label>Assign staff name<input required minLength="2" maxLength="100" value={staffName || selected.assigned_staff_name || ''} onChange={event => setStaffName(event.target.value)} placeholder="e.g. Maintenance Team" /></label><label>Assignment note<input value={staffNote} onChange={event => setStaffNote(event.target.value)} placeholder="Optional handoff detail" /></label><button type="submit" className="complaint-secondary-button" disabled={saving}>Assign / reassign</button></form>
                <form onSubmit={event => { event.preventDefault(); const body = progress.trim(); if (body) run(async () => { await addComplaintProgress(selected.id, body); setProgress(''); }); }}><label>Progress update<textarea required minLength="1" maxLength="4000" value={progress} onChange={event => setProgress(event.target.value)} placeholder="Share an update visible to the resident" /></label><button type="submit" className="complaint-secondary-button" disabled={saving}>Post update</button></form>
                {selected.status !== 'resolved' && selected.status !== 'closed' && <form onSubmit={event => { event.preventDefault(); const body = resolution.trim(); if (body) run(async () => { await resolveComplaint(selected.id, body); setResolution(''); }); }}><label>Resolution summary<textarea required minLength="5" maxLength="5000" value={resolution} onChange={event => setResolution(event.target.value)} placeholder="Describe the completed repair" /></label><button type="submit" className="resident-primary-action" disabled={saving}><Check size={14} /> Resolve complaint</button></form>}
              </div>
              <div className="complaint-attachments"><h3>Complaint and resolution evidence</h3>{selected.attachments.map(file => <button type="button" key={file.id} onClick={() => openAttachment(file.id)}><ImagePlus size={13} /> {file.filename} · {(file.byte_size / 1024).toFixed(0)} KB</button>)}<label className="complaint-admin-evidence"><ImagePlus size={13} /> Upload image<input type="file" accept="image/jpeg,image/png,image/webp,image/gif" onChange={event => { const file = event.target.files?.[0]; if (file) run(async () => { await uploadComplaintAttachment(selected.id, file); event.target.value = ''; }); }} /></label></div>
              <h3 className="complaint-history-title">Shared timeline</h3><ol className="complaint-history">{selected.updates.map(row => <li key={row.id}><span className="history-marker"><span /></span><div><strong>{row.author_name}</strong><time>{formatDate(row.created_at)}</time><p>{row.body}</p></div></li>)}</ol>
              {selected.resolutions.length > 0 && <section className="complaint-resolution"><span className="resident-date">RESOLUTION RECORDS</span>{selected.resolutions.map(row => <p key={row.id}>{row.summary}<small> · {row.status}</small></p>)}</section>}
            </> : <div className="complaint-detail-empty"><ClipboardList size={24} /><h2>{loading ? 'Loading complaints' : 'Select a complaint'}</h2><p>Choose a resident request to review its history and manage its progress.</p></div>}
          </div>
        </section>
      </div>
    </main>
  </div>;
}
