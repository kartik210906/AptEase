import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ArrowDownRight, ArrowRight, Bell, CalendarDays, Check, ChevronRight,
  CircleHelp, ClipboardList, FileText, Home, Lightbulb, LogOut,
  MessageCircle, Plus, ShieldCheck, Sparkles, UsersRound, Wallet,
} from 'lucide-react';
import BrandMark from '../components/BrandMark.jsx';
import '../resident-dashboard-refinement.css';
import { residentDashboardData as data } from '../features/resident/dashboardData.js';
import { getResidentState } from '../lib/residentApi.js';
import { getComplaints } from '../lib/complaintApi.js';
import { logoutAccount } from '../lib/authApi.js';

const plannedModules = [
  ['Complaints', ClipboardList], ['Visitors', ShieldCheck], ['Maintenance', Wallet],
  ['Amenities', CalendarDays], ['Community', UsersRound], ['AptEase AI', Sparkles], ['Documents', FileText],
];

function dueLabel(day) {
  const now = new Date();
  const due = new Date(now.getFullYear(), now.getMonth(), day);
  if (due < now) due.setMonth(due.getMonth() + 1);
  return due.toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });
}

function readSaved(key, fallback) {
  try { const saved = JSON.parse(localStorage.getItem(key)); return saved ?? fallback; } catch { return fallback; }
}

function dashboardSnapshot(complaints = []) {
  const storedVisitors = readSaved('aptease.resident.visitors.v1', null);
  const visitors = Array.isArray(storedVisitors) ? storedVisitors : [];
  const storedBookings = readSaved('aptease.resident.amenities.v1', null);
  const bookings = Array.isArray(storedBookings) ? storedBookings : [];
  const community = readSaved('aptease.resident.community.v1', null);
  let localMaintenancePaid = false;
  try { const paid = localStorage.getItem('aptease.resident.maintenance.v1.current-paid'); localMaintenancePaid = paid === 'yes' || paid === 'true'; } catch { /* Use the supplied balance when storage is blocked. */ }
  const inProgress = complaints.filter(item => ['assigned', 'in_progress', 'reopened'].includes(item.status)).length;
  const awaiting = complaints.filter(item => ['submitted', 'under_review'].includes(item.status)).length;
  const resolved = complaints.filter(item => ['resolved', 'closed'].includes(item.status)).length;
  const latestComplaint = complaints[0] ? { ...complaints[0], id: complaints[0].complaint_number, updated: new Date(complaints[0].updated_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' }) } : { id: '', title: 'No complaints yet', status: 'No requests', updated: '', history: [] };
  const nextVisitor = visitors.find(item => item.status === 'Expected') || visitors[0];
  const nextBooking = bookings.find(item => item.status === 'Confirmed');
  const announcements = Array.isArray(community?.posts) ? community.posts.slice(0, 2).map(post => ({ ...post, date: post.time || post.date })) : data.announcements;
  const visitorDate = nextVisitor ? new Date(`${nextVisitor.date}T${nextVisitor.time || '12:00'}`) : null;
  const visitorSchedule = visitorDate ? `${visitorDate.toLocaleDateString('en-IN', { weekday: 'long' })} · ${visitorDate.toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' })}` : data.visitor.schedule;
  const bookingTime = nextBooking ? `${new Date(`${nextBooking.date}T12:00:00`).toLocaleDateString('en-IN', { weekday: 'long' })} · ${nextBooking.slot}` : data.booking.time;
  return {
    maintenance: { ...data.maintenance, due: localMaintenancePaid ? 0 : data.maintenance.due, status: localMaintenancePaid ? 'Paid' : data.maintenance.status },
    complaints: { inProgress, awaitingYou: awaiting, resolvedThisMonth: resolved, latest: latestComplaint },
    visitor: nextVisitor ? { ...data.visitor, name: nextVisitor.name, relation: nextVisitor.relation, pass: nextVisitor.id, schedule: visitorSchedule } : data.visitor,
    booking: nextBooking ? { ...data.booking, facility: nextBooking.facility, time: bookingTime, status: nextBooking.status } : data.booking,
    eventGoing: community?.going,
    announcements,
  };
}

export default function ResidentDashboard() {
  const navigate = useNavigate();
  const [apiStatus, setApiStatus] = useState('connecting');
  const [snapshotVersion, setSnapshotVersion] = useState(0);
  const [complaints, setComplaints] = useState([]);
  const dashboard = useMemo(() => dashboardSnapshot(complaints), [snapshotVersion, complaints]);
  const dueDate = useMemo(() => dueLabel(data.maintenance.dayOfMonth), []);
  const greeting = new Date().getHours() < 12 ? 'Good morning' : new Date().getHours() < 18 ? 'Good afternoon' : 'Good evening';

  useEffect(() => {
    let active = true;
    const keys = ['visitors', 'maintenance-paid', 'amenities', 'community'];
    Promise.all([...keys.map(module => getResidentState(module)), getComplaints()]).then(results => {
      if (!active) return;
      const cacheKeys = ['aptease.resident.visitors.v1', 'aptease.resident.maintenance.v1.current-paid', 'aptease.resident.amenities.v1', 'aptease.resident.community.v1'];
      results.slice(0, 4).forEach((result, index) => {
        if (result.value === null || result.value === undefined) return;
        try { localStorage.setItem(cacheKeys[index], JSON.stringify(result.value)); } catch { /* The dashboard can still render from the API response status. */ }
      });
      setComplaints(results[4]);
      setApiStatus('connected');
      setSnapshotVersion(version => version + 1);
    }).catch(() => { if (active) setApiStatus('offline'); });
    return () => { active = false; };
  }, []);

  return <div className="resident-shell">
    <aside className="resident-sidebar">
      <Link to="/" className="wordmark resident-brand"><BrandMark size={30} /><span>Apt<span>Ease</span></span></Link>
      <div className="resident-society"><span className="society-avatar"><Home size={15} /></span><span><strong>{data.user.society}</strong><small>{data.user.tower} · {data.user.flat}</small></span></div>
      <div className="resident-nav-label">YOUR HOME</div>
      <nav className="resident-nav" aria-label="Resident portal modules">
        <a className="resident-nav-item active" href="#dashboard"><Home size={16} /><span>Dashboard</span></a>
        {plannedModules.map(([label, Icon]) => ['Complaints', 'Visitors', 'Maintenance', 'Amenities', 'Community', 'AptEase AI', 'Documents'].includes(label)
          ? <Link className="resident-nav-item" key={label} to={{ Complaints: '/resident/complaints', Visitors: '/resident/visitors', Maintenance: '/resident/maintenance', Amenities: '/resident/amenities', Community: '/resident/community', 'AptEase AI': '/resident/ai', Documents: '/resident/documents' }[label]}><Icon size={16} /><span>{label}</span><ChevronRight size={13} /></Link>
          : <span className="resident-nav-item planned" key={label} aria-disabled="true" title="This module is part of a later development stage"><Icon size={16} /><span>{label}</span><span className="planned-dot" /></span>)}
      </nav>
      <div className="resident-sidebar-bottom">
        <div className="resident-help"><CircleHelp size={16} /><span>Need a hand?<small>Community support</small></span><ChevronRight size={14} /></div>
        <button type="button" className="resident-signout" onClick={async () => { await logoutAccount(); navigate('/auth/resident'); }}><LogOut size={15} /> Sign out</button>
      </div>
    </aside>

    <main className="resident-main" id="dashboard">
      <header className="resident-topbar">
        <div><span className="portal-kicker">RESIDENT PORTAL <span className="demo-pill">{apiStatus === 'connected' ? 'API CONNECTED' : apiStatus === 'offline' ? 'LOCAL CACHE' : 'CONNECTING'}</span></span><p>{data.user.society} <span>·</span> {data.user.tower} / {data.user.flat}</p></div>
        <div className="resident-top-actions"><button className="resident-icon-button" aria-label="Notifications"><Bell size={17} /><i /></button><div className="resident-profile"><span className="resident-avatar">RS</span><span><strong>{data.user.name}</strong><small>{data.user.accountType}</small></span><ChevronRight size={15} /></div></div>
      </header>

      <div className="resident-content">
        <section className="resident-welcome">
          <div><div className="resident-date">{new Date().toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'long' })}</div><h1>{greeting}, {data.user.name.split(' ')[0]}<span className="greeting-dot">.</span></h1><p>Here’s what’s happening around your home.</p></div>
          <a className="resident-primary-action" href="#quick-actions"><Plus size={16} /> Quick actions</a>
        </section>

        <section className="resident-summary-grid" aria-label="Home summary">
          <article className="resident-summary maintenance-summary" id="maintenance">
            <div className="summary-topline"><span className="summary-icon"><Wallet size={17} /></span><span className="summary-status"><i /> {dashboard.maintenance.status}</span></div>
            <span className="summary-label">Maintenance balance</span><strong className="summary-value">₹{dashboard.maintenance.due.toLocaleString('en-IN')}</strong>
            <div className="summary-foot"><span>Next due · {dueDate}</span><Link to="/resident/maintenance">View details <ArrowRight size={13} /></Link></div>
          </article>
          <article className="resident-summary complaint-summary" id="complaints">
            <div className="summary-topline"><span className="summary-icon"><ClipboardList size={17} /></span><Link className="summary-link" to="/resident/complaints">Complaint history <ArrowRight size={13} /></Link></div>
            <span className="summary-label">Your requests</span><strong className="summary-value">{dashboard.complaints.inProgress + dashboard.complaints.awaitingYou + dashboard.complaints.resolvedThisMonth}<small> active & recent</small></strong>
            <div className="summary-foot"><span>{dashboard.complaints.inProgress} in progress · {dashboard.complaints.resolvedThisMonth} resolved</span><span className="mini-progress"><i /></span></div>
          </article>
          <article className="resident-summary visitor-summary" id="visitors">
            <div className="summary-topline"><span className="summary-icon"><ShieldCheck size={17} /></span><span className="summary-label-inline">Next visitor</span><span className="visitor-pass">PASS {data.visitor.pass}</span></div>
            <strong className="visitor-name">{dashboard.visitor.name}</strong><span className="visitor-relation">{dashboard.visitor.relation} · {dashboard.visitor.schedule}</span>
            <div className="summary-foot"><span>Entry pass is ready for security</span><Link to="/resident/visitors">Visitor details <ArrowRight size={13} /></Link></div>
          </article>
        </section>

        <section className="resident-lower-grid">
          <div className="resident-column">
            <section className="resident-panel updates-panel" id="community">
              <div className="panel-heading"><div><span className="panel-eyebrow">FROM YOUR COMMUNITY</span><h2>Society updates</h2></div><Link to="/resident/community">All updates <ArrowRight size={14} /></Link></div>
              <div className="announcement-list">{dashboard.announcements.map(item => <article className="announcement-row" key={item.id}>
                <span className={`announcement-mark ${item.pinned ? 'pinned' : ''}`}>{item.pinned ? <Bell size={15} /> : <MessageCircle size={15} />}</span>
                <div className="announcement-copy"><div className="announcement-meta"><span>{item.category}</span>{item.pinned && <span className="pin-label">PINNED</span>}<time>{item.date}</time></div><h3>{item.title}</h3><p>{item.detail}</p></div>
                <ChevronRight className="announcement-arrow" size={16} />
              </article>)}</div>
              <Link className="panel-bottom-link" to="/resident/community">Open community hub <ArrowRight size={14} /></Link>
            </section>

            <section className="resident-panel complaint-update-panel" id="complaint-update">
              <div className="panel-heading"><div><span className="panel-eyebrow">LATEST REQUEST</span><h2>Complaint update</h2></div><span className="status-chip"><i /> {dashboard.complaints.latest.status}</span></div>
              <Link to="/resident/complaints" className="complaint-update"><span className="complaint-icon"><ClipboardList size={17} /></span><div><span className="complaint-id">{dashboard.complaints.latest.id || 'COMPLAINTS'} <span>·</span> {dashboard.complaints.latest.updated}</span><h3>{dashboard.complaints.latest.title}</h3><p>{dashboard.complaints.latest.updates?.at(-1)?.body || dashboard.complaints.latest.history?.at(-1)?.detail || 'Open complaint management to submit and track a request.'}</p></div><ArrowDownRight size={17} className="update-arrow" /></Link>
              <div className="complaint-timeline"><span className="timeline-line" /><span className="timeline-step done"><Check size={10} /></span><span className="timeline-step current" /><span className="timeline-step" /><div className="timeline-labels"><span>Received</span><span>In progress</span><span>Resolved</span></div></div>
            </section>
          </div>

          <div className="resident-column">
            <section className="resident-panel schedule-panel">
              <div className="panel-heading"><div><span className="panel-eyebrow">YOUR PLANS</span><h2>Coming up</h2></div><CalendarDays size={17} className="panel-heading-icon" /></div>
              <Link className="upcoming-item upcoming-link" to="/resident/amenities"><div className="event-datebox"><strong>{new Date().getDate()}</strong><small>{new Date().toLocaleDateString('en-IN', { month: 'short' }).toUpperCase()}</small></div><div className="upcoming-copy"><span className="upcoming-type">AMENITY BOOKING <i className="confirmed-dot" /> {dashboard.booking.status}</span><h3>{dashboard.booking.facility}</h3><p>{dashboard.booking.time}</p></div></Link>
              <Link className="upcoming-item upcoming-link" to="/resident/community"><div className="event-datebox event-datebox-alt"><UsersRound size={17} /></div><div className="upcoming-copy"><span className="upcoming-type">COMMUNITY EVENT <i className="event-dot" /> {dashboard.eventGoing ? 'You are going' : data.event.going}</span><h3>{data.event.name}</h3><p>{data.event.time} · {data.event.location}</p></div></Link>
              <Link className="panel-bottom-link" to="/resident/community">See your community calendar <ArrowRight size={14} /></Link>
            </section>

            <Link className="resident-ai-card resident-ai-card-link" to="/resident/ai">
              <div className="ai-card-head"><span className="ai-spark"><Sparkles size={16} /></span><div><span>APTEASE AI <i>PREVIEW</i></span><h2>A thoughtful heads-up</h2></div><span className="ai-orbit" /></div>
              <p>{data.suggestion.detail}</p><span className="resident-ai-card-cta">See the announcement <ArrowRight size={13} /></span>
            </Link>

            <section className="resident-quick-actions" id="quick-actions">
              <div className="panel-heading"><div><span className="panel-eyebrow">MAKE YOURSELF AT HOME</span><h2>Quick actions</h2></div></div>
              <div className="quick-action-grid"><Link to="/resident/complaints"><span><Plus size={15} /></span><small>New complaint</small></Link><Link to="/resident/visitors"><span><UsersRound size={15} /></span><small>Invite a visitor</small></Link><Link to="/resident/maintenance"><span><Wallet size={15} /></span><small>Maintenance</small></Link><Link to="/resident/community"><span><CalendarDays size={15} /></span><small>Community</small></Link></div>
            </section>
          </div>
        </section>
        <footer className="resident-page-footer"><span><Lightbulb size={13} /> Dashboard information is illustrative demo data.</span><span>AptEase · Connected living</span></footer>
      </div>
    </main>
  </div>;
}
