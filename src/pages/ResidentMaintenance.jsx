import { useState } from 'react';
import { Link, NavLink } from 'react-router-dom';
import { ArrowLeft, ArrowRight, Bell, CalendarDays, Check, ChevronRight, CircleHelp, CreditCard, Download, FileText, Home, LogOut, ShieldCheck, Sparkles, UsersRound, Wallet } from 'lucide-react';
import BrandMark from '../components/BrandMark.jsx';
import '../resident-dashboard-refinement.css';
import { residentDashboardData as data } from '../features/resident/dashboardData.js';
import { useResidentState } from '../features/resident/useResidentState.js';

const STORAGE_KEY = 'aptease.resident.maintenance.v1';
const moduleLinks = [['Complaints', FileText, '/resident/complaints'], ['Visitors', ShieldCheck, '/resident/visitors'], ['Maintenance', Wallet, '/resident/maintenance'], ['Amenities', CalendarDays, '/resident/amenities'], ['Community', UsersRound, '/resident/community'], ['AptEase AI', Sparkles, '/resident/ai'], ['Documents', FileText, '/resident/documents']];
const baseRecords = [
  { id: 'INV-2025-11', label: 'November maintenance', amount: 4250, date: '10 Nov 2025', status: 'Paid', method: 'UPI' },
  { id: 'INV-2025-10', label: 'October maintenance', amount: 4250, date: '10 Oct 2025', status: 'Paid', method: 'UPI' },
  { id: 'INV-2025-09', label: 'September maintenance', amount: 4250, date: '10 Sep 2025', status: 'Paid', method: 'Bank transfer' },
];
function readRecords() { try { const value = JSON.parse(localStorage.getItem(STORAGE_KEY)); if (Array.isArray(value)) return value; } catch { /* Use the supplied billing history. */ } return baseRecords; }

export default function ResidentMaintenance() {
  const [records, setRecords, apiStatus] = useResidentState('maintenance-records', STORAGE_KEY, readRecords);
  const [paid, setPaid] = useResidentState('maintenance-paid', `${STORAGE_KEY}.current-paid`, () => { try { return localStorage.getItem(`${STORAGE_KEY}.current-paid`) === 'yes'; } catch { return false; } });
  const [notice, setNotice] = useState('');
  const dueDate = new Date(new Date().getFullYear(), new Date().getMonth(), data.maintenance.dayOfMonth);
  if (dueDate < new Date()) dueDate.setMonth(dueDate.getMonth() + 1);
  const dueText = dueDate.toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' });
  const outstanding = paid ? 0 : data.maintenance.due;

  function payDemo() {
    if (paid) return;
    const receipt = { id: `PAY-${String(Date.now()).slice(-6)}`, label: 'Monthly maintenance', amount: data.maintenance.due, date: new Date().toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }), status: 'Paid', method: 'UPI' };
    const next = [receipt, ...records]; setRecords(next); setPaid(true); setNotice(`Payment recorded. Receipt ${receipt.id} is ready.`);
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(next)); localStorage.setItem(`${STORAGE_KEY}.current-paid`, 'yes'); } catch { /* Keep this session usable if storage is blocked. */ }
  }

  return <div className="resident-shell complaint-route-shell">
    <aside className="resident-sidebar"><Link to="/" className="wordmark resident-brand"><BrandMark size={30} /><span>Apt<span>Ease</span></span></Link><div className="resident-society"><span className="society-avatar"><Home size={15} /></span><span><strong>{data.user.society}</strong><small>{data.user.tower} · {data.user.flat}</small></span></div><div className="resident-nav-label">YOUR HOME</div><nav className="resident-nav" aria-label="Resident portal modules"><NavLink end to="/resident" className={({ isActive }) => `resident-nav-item ${isActive ? 'active' : ''}`}><Home size={16} /><span>Dashboard</span></NavLink>{moduleLinks.map(([label, Icon, href]) => ['Complaints', 'Visitors', 'Maintenance', 'Amenities', 'Community', 'AptEase AI', 'Documents'].includes(label) ? <NavLink key={label} to={href} className={({ isActive }) => `resident-nav-item ${isActive ? 'active' : ''}`}><Icon size={16} /><span>{label}</span></NavLink> : <a className="resident-nav-item planned" key={label} href={href} aria-disabled="true"><Icon size={16} /><span>{label}</span><span className="planned-dot" /></a>)}</nav><div className="resident-sidebar-bottom"><div className="resident-help"><CircleHelp size={16} /><span>Need a hand?<small>Community support</small></span><ChevronRight size={14} /></div><Link to="/" className="resident-signout"><LogOut size={15} /> Back to AptEase</Link></div></aside>
    <main className="resident-main"><header className="resident-topbar"><div><span className="portal-kicker">RESIDENT PORTAL <span className="demo-pill">{apiStatus === 'connected' ? 'API CONNECTED' : apiStatus === 'offline' ? 'LOCAL CACHE' : 'CONNECTING'}</span></span><p>{data.user.society} <span>·</span> {data.user.tower} / {data.user.flat}</p></div><div className="resident-top-actions"><button className="resident-icon-button" aria-label="Notifications"><Bell size={17} /></button><div className="resident-profile"><span className="resident-avatar">RS</span><span><strong>{data.user.name}</strong><small>{data.user.accountType}</small></span></div></div></header>
      <div className="resident-content complaint-content"><Link className="complaint-back-link" to="/resident"><ArrowLeft size={14} /> Resident dashboard</Link><section className="complaint-page-heading"><div><span className="resident-date">RESIDENT SERVICES</span><h1>Maintenance &amp; payments</h1><p>Review your society charges and keep payment receipts in one place.</p></div></section>
        <section className="maintenance-balance-panel"><div><span className="resident-date">CURRENT MAINTENANCE</span><h2>{paid ? 'Payment received' : 'Balance due'}</h2><strong className="maintenance-due-amount">₹{outstanding.toLocaleString('en-IN')}</strong><p>{paid ? 'Your monthly maintenance payment has been recorded.' : `Due ${dueText} · ${data.user.tower}, ${data.user.flat}`}</p></div><div className="maintenance-balance-action">{paid ? <span className="maintenance-paid-state"><Check size={15} /> Paid</span> : <button type="button" className="resident-primary-action" onClick={payDemo}><CreditCard size={15} /> Pay maintenance</button>}<small>Secure demo payment · No money is charged</small></div></section>
        {notice && <div className="maintenance-receipt-notice" role="status"><Check size={15} />{notice}</div>}
        <section className="maintenance-history-panel"><div className="complaint-list-heading"><div><span className="resident-date">ACCOUNT ACTIVITY</span><h2>Payment history</h2><p>Receipts and recent maintenance contributions</p></div><span className="maintenance-history-count">{records.length} records</span></div><div className="maintenance-table-wrap"><table className="maintenance-table"><thead><tr><th>Charge</th><th>Receipt</th><th>Date</th><th>Amount</th><th>Status</th><th>Method</th></tr></thead><tbody>{records.map(record => <tr key={record.id}><td><strong>{record.label}</strong></td><td>{record.id}</td><td>{record.date}</td><td className="maintenance-amount-cell">₹{record.amount.toLocaleString('en-IN')}</td><td><span className="complaint-state state-resolved">{record.status}</span></td><td>{record.method}</td></tr>)}</tbody></table>{records.length === 0 && <p className="complaint-empty">No payments have been recorded yet.</p>}</div></section>
        <footer className="resident-page-footer"><span>Payment actions are simulated and saved locally for this frontend demo.</span><span>AptEase · Connected living</span></footer>
      </div>
    </main>
  </div>;
}
