import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, ArrowRight, Building2, Check, ClipboardList, ContactRound, FileText, ShieldCheck, UsersRound, Waves, X } from 'lucide-react';
import BrandMark from '../../../components/BrandMark.jsx';
import { planById } from '../data/plans.js';
import { getApplication, updateApplication } from '../services/applicationStore.js';

const stateClass = status => `state-${status.toLowerCase().replaceAll(' ', '-')}`;

function DetailBlock({ title, Icon, children }) {
  return <section className="application-detail-block"><div className="detail-block-heading"><span><Icon size={15} /></span><h2>{title}</h2></div>{children}</section>;
}

export default function ApplicationDetails() {
  const { applicationId } = useParams();
  const navigate = useNavigate();
  const [application, setApplication] = useState(() => getApplication(applicationId));
  const [action, setAction] = useState('');
  const [reason, setReason] = useState('');
  const [error, setError] = useState('');
  const [confirmation, setConfirmation] = useState('');
  if (!application) return <main className="application-status-page"><div className="registration-result-card"><h1>Application not found</h1><p>This reference does not match an application saved in this browser.</p><Link to="/super-admin/applications" className="reg-continue">Back to applications <ArrowRight size={15} /></Link></div></main>;
  const plan = planById(application.data.plan.id);
  const buildingTotal = application.data.structure.buildings.reduce((sum, item) => sum + (+item.floors || 0) * (+item.wings || 0) * (+item.flatsPerFloor || 0), 0);
  const commit = (status, changes) => {
    const updated = updateApplication(application.id, { status, ...changes });
    setApplication(updated);
    setAction('');
    setReason('');
    setError('');
    setConfirmation(status === 'Approved' ? 'Approved in this frontend demonstration. Society access has not been activated.' : status === 'Rejected' ? 'Rejection saved in this frontend demonstration.' : status === 'Under Review' ? 'Application marked under review in this frontend demonstration.' : 'Information request saved and shown on the application status page.');
  };
  const submitAction = event => {
    event.preventDefault();
    if (action === 'approve') return commit('Approved', { note: 'Approved in the AptEase frontend demonstration.' });
    if (action === 'review') return commit('Under Review', { note: 'Application marked under review in the frontend demonstration.' });
    if (!reason.trim()) {
      setError(action === 'reject' ? 'Enter a rejection reason before continuing.' : 'Enter the information you would like the representative to provide.');
      return;
    }
    if (action === 'reject') commit('Rejected', { rejectionReason: reason.trim(), note: `Rejection reason: ${reason.trim()}` });
    if (action === 'request') commit('Additional Information Required', { additionalInformationRequest: reason.trim(), note: `Additional information requested: ${reason.trim()}` });
  };

  return <main className="admin-applications-page">
    <header className="standalone-header"><Link to="/" className="wordmark"><BrandMark size={29} /><span>Apt<span>Ease</span></span></Link><div className="admin-crumb"><ShieldCheck size={14} /> Super Admin · Review</div><Link className="back-link" to="/super-admin/applications"><ArrowLeft size={14} /> All applications</Link></header>
    <div className="application-detail-content"><Link className="detail-back-link" to="/super-admin/applications"><ArrowLeft size={14} /> Back to applications</Link>
      <div className="application-detail-title"><div><span className="reg-kicker">DEMO REFERENCE · {application.id}</span><h1>{application.data.society.name}</h1><p>{application.data.society.city}, {application.data.society.state} <i>·</i> Submitted {new Date(application.submittedAt).toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' })}</p></div><span className={`status-state-tag ${stateClass(application.status)}`}>{application.status}</span></div>
      {confirmation && <div className="admin-action-confirmation"><Check size={16} /><span>{confirmation}</span><button type="button" onClick={() => setConfirmation('')} aria-label="Dismiss confirmation"><X size={14} /></button></div>}
      <div className="application-detail-layout"><div className="application-detail-sections">
        <DetailBlock title="Society information" Icon={Building2}><div className="admin-detail-data"><div><small>Society type</small><strong>{application.data.society.type}</strong></div><div><small>Established</small><strong>{application.data.society.establishedYear || 'Not provided'}</strong></div><div className="wide"><small>Address</small><strong>{[application.data.society.address, application.data.society.city, application.data.society.state, application.data.society.pinCode, application.data.society.country].filter(Boolean).join(', ')}</strong></div><div><small>Registration number</small><strong>{application.data.society.registrationNumber || 'Not applicable'}</strong></div><div><small>Website</small><strong>{application.data.society.website || 'Not provided'}</strong></div>{application.data.society.description && <div className="wide"><small>About</small><strong>{application.data.society.description}</strong></div>}</div></DetailBlock>
        <DetailBlock title="Primary contact" Icon={ContactRound}><div className="admin-detail-data"><div><small>Name</small><strong>{application.data.contact.name}</strong></div><div><small>Designation</small><strong>{application.data.contact.designation === 'Other' ? application.data.contact.otherDesignation : application.data.contact.designation}</strong></div><div><small>Email</small><strong>{application.data.contact.email}</strong></div><div><small>Mobile</small><strong>{application.data.contact.mobile}</strong></div><div><small>Alternate</small><strong>{application.data.contact.alternate || 'Not provided'}</strong></div><div><small>Preferred communication</small><strong>{application.data.contact.communication}</strong></div></div></DetailBlock>
        <DetailBlock title="Apartment structure" Icon={UsersRound}><div className="admin-structure-metrics"><div><small>Buildings</small><strong>{application.data.structure.buildings.length}</strong></div><div><small>Residential flats</small><strong>{buildingTotal}</strong></div><div><small>Occupied / vacant</small><strong>{application.data.structure.occupied} / {application.data.structure.vacant}</strong></div><div><small>Commercial units</small><strong>{application.data.structure.commercialUnits}</strong></div></div><div className="admin-building-list">{application.data.structure.buildings.map((building, index) => <div key={`${building.name}-${index}`}><Building2 size={14} /><strong>{building.name}</strong><span>{building.floors} floors · {building.wings} wings · {building.flatsPerFloor} flats per floor</span></div>)}</div></DetailBlock>
        <DetailBlock title="Facilities configuration" Icon={Waves}>{application.data.facilities.length ? <div className="admin-facility-list">{application.data.facilities.map(facility => <article key={facility.id}><div><strong>{facility.name}</strong><span>{facility.availability}{facility.bookingRequired ? ' · Booking required' : ' · No booking required'}</span></div><p>{facility.description || 'No description'}{facility.hours ? ` · ${facility.hours}` : ''}{facility.capacity ? ` · Capacity ${facility.capacity}` : ''}</p>{facility.notes && <small>{facility.notes}</small>}</article>)}</div> : <p className="detail-none">No facilities were selected.</p>}</DetailBlock>
        <DetailBlock title="Subscription plan" Icon={ShieldCheck}><div className="admin-selected-plan"><span><strong>{plan.name}</strong><small>{plan.description}</small></span><b>{plan.priceLabel}{plan.cadence}</b></div><p className="admin-plan-modules">{plan.modules.length} enabled capabilities configured in this demo selection. {application.data.plan.id !== 'free' && `Billing preference: ${application.data.plan.billing}.`}</p></DetailBlock>
        <DetailBlock title="Submitted documents" Icon={FileText}><p className="detail-none">No document upload is part of this registration prototype, so there are no submitted files to review.</p></DetailBlock>
      </div>
      <aside className="application-review-actions"><span className="reg-kicker">REVIEW ACTIONS</span><h2>Application decision</h2><p>Actions update only the local demonstration record.</p>
        {!action ? <div className="review-action-buttons"><button className="start-review-application" type="button" onClick={() => setAction('review')}><ClipboardList size={15} /> Mark under review</button><button className="approve-application" type="button" onClick={() => setAction('approve')}><Check size={15} /> Approve application</button><button className="request-info-application" type="button" onClick={() => setAction('request')}><ArrowRight size={15} /> Request more information</button><button className="reject-application" type="button" onClick={() => setAction('reject')}><X size={15} /> Reject application</button></div> : <form className="review-action-form" onSubmit={submitAction}><span className={`action-form-label ${action}`}>{action === 'approve' ? 'Confirm demo approval' : action === 'review' ? 'Start demonstration review' : action === 'reject' ? 'Rejection reason' : 'Information requested'}</span>{action === 'approve' ? <p>This marks the application approved in this browser. No society account or subscription will be activated.</p> : action === 'review' ? <p>This marks the application as under review in this browser. It does not start a real review.</p> : <><label htmlFor="review-action-reason">{action === 'reject' ? 'Why is the application being rejected?' : 'What should the representative provide?'}</label><textarea id="review-action-reason" rows="4" value={reason} onChange={event => setReason(event.target.value)} placeholder={action === 'reject' ? 'Enter a clear reason' : 'Describe the additional information needed'} /></>}{error && <p className="reg-global-error" role="alert">{error}</p>}<div className="review-action-form-buttons"><button type="button" className="reg-back-button" onClick={() => { setAction(''); setError(''); }}>Cancel</button><button type="submit" className={`reg-continue ${action === 'reject' ? 'reject-confirm' : ''}`}>{action === 'approve' ? 'Confirm approval' : action === 'review' ? 'Mark under review' : action === 'reject' ? 'Save rejection' : 'Send request'} <ArrowRight size={14} /></button></div></form>}
        {application.status === 'Approved' && <div className="approved-next-step"><span><Check size={13} /></span><div><strong>Next onboarding step</strong><p>Prepare society administration access in a future product stage. This approval is a frontend simulation only.</p></div></div>}
        {application.status === 'Rejected' && <div className="reviewer-note"><strong>Rejection note</strong><p>{application.rejectionReason}</p></div>}
        {application.status === 'Additional Information Required' && <div className="reviewer-note"><strong>Request sent to representative</strong><p>{application.additionalInformationRequest}</p></div>}
        <div className="admin-action-timeline"><div className="detail-block-heading"><span><ClipboardList size={14} /></span><h2>Review history</h2></div>{application.history.map((item, index) => <div className="admin-history-row" key={`${item.status}-${item.at}-${index}`}><i /><span><strong>{item.status}</strong><small>{new Date(item.at).toLocaleString('en-IN')}</small>{item.note && <p>{item.note}</p>}</span></div>)}</div>
      </aside></div>
    </div>
  </main>;
}
