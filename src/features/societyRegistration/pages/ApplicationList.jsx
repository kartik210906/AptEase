import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Building2, Search, ShieldCheck, UsersRound } from 'lucide-react';
import BrandMark from '../../../components/BrandMark.jsx';
import { listApplications } from '../services/applicationStore.js';
import { planById } from '../data/plans.js';

const filters = ['All statuses', 'Draft', 'Submitted', 'Under Review', 'Additional Information Required', 'Approved', 'Rejected'];
const stateClass = status => `state-${status.toLowerCase().replaceAll(' ', '-')}`;

export default function ApplicationList() {
  const [applications, setApplications] = useState(listApplications);
  const [query, setQuery] = useState('');
  const [filter, setFilter] = useState('All statuses');
  const filtered = useMemo(() => applications.filter(app => {
    const text = `${app.id} ${app.data.society.name} ${app.data.society.city} ${app.data.contact.name} ${app.data.contact.email}`.toLowerCase();
    return (!query || text.includes(query.toLowerCase())) && (filter === 'All statuses' || app.status === filter);
  }), [applications, query, filter]);
  const reload = () => setApplications(listApplications());

  return <main className="admin-applications-page">
    <header className="standalone-header"><Link to="/" className="wordmark"><BrandMark size={29} /><span>Apt<span>Ease</span></span></Link><div className="admin-crumb"><ShieldCheck size={14} /> Super Admin · Application review</div><Link className="back-link" to="/superadmin">Back to Super Admin</Link></header>
    <div className="admin-applications-content"><div className="admin-page-heading"><div><span className="reg-kicker">APTEASE SUPER ADMIN · FRONTEND DEMONSTRATION</span><h1>Society applications</h1><p>Review society registration submissions saved in this browser.</p></div><button type="button" className="admin-refresh" onClick={reload}>Refresh list</button></div>
      <div className="admin-app-stats"><div><span className="admin-stat-icon"><Building2 size={16} /></span><span><small>APPLICATIONS</small><strong>{applications.length}</strong></span></div><div><span className="admin-stat-icon"><UsersRound size={16} /></span><span><small>AWAITING REVIEW</small><strong>{applications.filter(app => ['Submitted', 'Under Review', 'Additional Information Required'].includes(app.status)).length}</strong></span></div><div><span className="admin-stat-icon"><ShieldCheck size={16} /></span><span><small>APPROVED IN DEMO</small><strong>{applications.filter(app => app.status === 'Approved').length}</strong></span></div></div>
      <div className="admin-filter-bar"><label className="admin-search"><Search size={16} /><input aria-label="Search applications" placeholder="Search society, reference or contact" value={query} onChange={event => setQuery(event.target.value)} /></label><label className="admin-status-filter"><span>Status</span><select value={filter} onChange={event => setFilter(event.target.value)}>{filters.map(item => <option key={item}>{item}</option>)}</select></label></div>
      <section className="admin-application-table-wrap"><table className="admin-application-table"><thead><tr><th>Society</th><th>Representative</th><th>Plan</th><th>Submitted</th><th>Status</th><th aria-label="Open" /></tr></thead><tbody>{filtered.map(app => <tr key={app.id} onClick={() => { window.location.href = `/super-admin/applications/${encodeURIComponent(app.id)}`; }} tabIndex="0" onKeyDown={event => { if (event.key === 'Enter') window.location.href = `/super-admin/applications/${encodeURIComponent(app.id)}`; }}>
        <td><strong>{app.data.society.name}</strong><small>{app.id} · {app.data.society.city}</small></td><td><strong>{app.data.contact.name}</strong><small>{app.data.contact.email}</small></td><td><span className="admin-plan-name">{planById(app.data.plan.id).name}</span><small>{app.data.plan.billing} preference</small></td><td><span>{new Date(app.submittedAt).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}</span><small>{app.data.structure.buildings.length} buildings · {app.data.facilities.length} facilities</small></td><td><span className={`status-state-tag ${stateClass(app.status)}`}>{app.status}</span></td><td><Link className="admin-row-arrow" to={`/super-admin/applications/${encodeURIComponent(app.id)}`} onClick={event => event.stopPropagation()} aria-label={`Review ${app.data.society.name}`}><ArrowRight size={15} /></Link></td>
      </tr>)}</tbody></table>
      {!filtered.length && <div className="admin-empty-state"><span><Building2 size={20} /></span><h2>{applications.length ? 'No matching applications' : 'No demo applications yet'}</h2><p>{applications.length ? 'Try another search or status filter.' : 'A society registration submitted from the landing page will appear here.'}</p>{applications.length > 0 && <button type="button" className="admin-refresh" onClick={() => { setQuery(''); setFilter('All statuses'); }}>Clear filters</button>}</div>}</section>
      <p className="admin-demo-footnote"><ShieldCheck size={13} /> Application decisions here are local frontend simulations. They do not create or activate society accounts.</p>
    </div>
  </main>;
}
