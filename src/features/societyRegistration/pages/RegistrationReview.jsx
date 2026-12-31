import { useState } from 'react';
import { ArrowLeft, ArrowRight, Building2, Check, ContactRound, Send, ShieldCheck, Waves } from 'lucide-react';
import { useNavigate, useOutletContext } from 'react-router-dom';
import { planById } from '../data/plans.js';
import { submitApplication } from '../services/applicationStore.js';

function ReviewSection({ title, editIndex, onEdit, children }) {
  return <section className="review-section"><div className="review-section-heading"><h2>{title}</h2><button type="button" onClick={() => onEdit(editIndex)}>Edit <ArrowRight size={12} /></button></div>{children}</section>;
}

function checkDraft(draft) {
  const society = draft.society;
  if (!society.name.trim() || !society.type || !society.address.trim() || !society.city.trim() || !society.state.trim() || !/^\d{6}$/.test(society.pinCode) || !society.country.trim() || !society.establishedYear) return 0;
  const contact = draft.contact;
  if (!contact.name.trim() || !/^\S+@\S+\.\S+$/.test(contact.email) || !/^\+?[\d\s()-]{8,18}$/.test(contact.mobile)) return 1;
  const total = (draft.structure.buildings || []).reduce((sum, item) => sum + (+item.floors || 0) * (+item.wings || 0) * (+item.flatsPerFloor || 0), 0);
  if (!total || (+draft.structure.occupied || 0) + (+draft.structure.vacant || 0) > total) return 2;
  return -1;
}

export default function RegistrationReview() {
  const { draft, updateDraft, navigateStep } = useOutletContext();
  const navigate = useNavigate();
  const [error, setError] = useState('');
  const plan = planById(draft.plan.id);
  const totalFlats = (draft.structure.buildings || []).reduce((sum, item) => sum + (+item.floors || 0) * (+item.wings || 0) * (+item.flatsPerFloor || 0), 0);
  const facilities = [...(draft.facilities || [])];
  const setConfirm = key => updateDraft({ confirmations: { ...draft.confirmations, [key]: !draft.confirmations[key] } });
  const edit = index => navigateStep(index);
  const submit = event => {
    event.preventDefault();
    const invalidStep = checkDraft(draft);
    if (invalidStep >= 0) {
      setError(`Please complete the required fields in Step ${invalidStep + 1} before submitting.`);
      navigateStep(invalidStep);
      return;
    }
    if (!draft.confirmations.terms || !draft.confirmations.privacy || !draft.confirmations.authorized) {
      setError('Please confirm all three acknowledgements before submitting.');
      return;
    }
    const application = submitApplication(draft);
    navigate('/application-submitted', { state: { application } });
  };

  return <>
    <div className="reg-page-heading"><span className="reg-heading-icon"><Send size={19} /></span><div><span className="reg-kicker">ONE LAST LOOK</span><h1>Review & submit</h1><p>Check the details below. You can edit any section before sending the demonstration application.</p></div></div>
    <form className="reg-form review-form" onSubmit={submit}>
      <div className="review-summary-list">
        <ReviewSection title="Society information" editIndex={0} onEdit={edit}><div className="review-data-grid"><div><span>Society name</span><strong>{draft.society.name || 'Not provided'}</strong></div><div><span>Type</span><strong>{draft.society.type}</strong></div><div className="review-wide"><span>Address</span><strong>{[draft.society.address, draft.society.city, draft.society.state, draft.society.pinCode, draft.society.country].filter(Boolean).join(', ') || 'Not provided'}</strong></div><div><span>Established</span><strong>{draft.society.establishedYear || 'Not provided'}</strong></div><div><span>Registration number</span><strong>{draft.society.registrationNumber || 'Not applicable'}</strong></div>{draft.society.website && <div><span>Website</span><strong>{draft.society.website}</strong></div>}</div></ReviewSection>
        <ReviewSection title="Primary contact" editIndex={1} onEdit={edit}><div className="review-data-grid"><div><span>Representative</span><strong>{draft.contact.name || 'Not provided'}</strong></div><div><span>Designation</span><strong>{draft.contact.designation === 'Other' ? draft.contact.otherDesignation : draft.contact.designation}</strong></div><div><span>Email</span><strong>{draft.contact.email || 'Not provided'}</strong></div><div><span>Mobile</span><strong>{draft.contact.mobile || 'Not provided'}</strong></div><div><span>Preferred contact</span><strong>{draft.contact.communication}</strong></div><div><span>Alternate number</span><strong>{draft.contact.alternate || 'Not provided'}</strong></div></div></ReviewSection>
        <ReviewSection title="Apartment structure" editIndex={2} onEdit={edit}><div className="review-structure-top"><div><span>Residential flats</span><strong>{totalFlats}</strong></div><div><span>Occupied</span><strong>{draft.structure.occupied || 0}</strong></div><div><span>Vacant</span><strong>{draft.structure.vacant || 0}</strong></div><div><span>Commercial</span><strong>{draft.structure.commercialUnits || 0}</strong></div></div><div className="review-building-list">{draft.structure.buildings.map((building, index) => <p key={`${building.name}-${index}`}><Building2 size={13} /><strong>{building.name}</strong><span>{building.floors} floors · {building.wings} wings · {building.flatsPerFloor} flats per floor</span></p>)}</div></ReviewSection>
        <ReviewSection title="Selected facilities" editIndex={3} onEdit={edit}><div className="review-facilities">{facilities.length ? facilities.map(item => <span key={item.id}><Waves size={12} />{item.name}<i>{item.availability}</i></span>) : <p>No facilities selected</p>}</div></ReviewSection>
        <ReviewSection title="Subscription plan" editIndex={4} onEdit={edit}><div className="review-plan-line"><span className="review-plan-icon"><ShieldCheck size={16} /></span><div><strong>{plan.name}</strong><small>{plan.priceLabel}{plan.cadence} {plan.id !== 'free' ? `· ${draft.plan.billing} billing preference` : '· Free Forever'}</small></div><span className="review-plan-includes">{plan.modules.length} capabilities included</span></div></ReviewSection>
      </div>

      <section className="review-confirmations"><div className="reg-section-heading"><h2>Confirm before submission</h2><span>All acknowledgements are required</span></div>
        <label className="reg-checkbox"><input type="checkbox" checked={draft.confirmations.terms} onChange={() => setConfirm('terms')} /><span className="checkbox-visual" /><span>I accept the Terms and Conditions for this demonstration application.</span></label>
        <label className="reg-checkbox"><input type="checkbox" checked={draft.confirmations.privacy} onChange={() => setConfirm('privacy')} /><span className="checkbox-visual" /><span>I acknowledge the Privacy Policy and understand how submitted information is represented in this prototype.</span></label>
        <label className="reg-checkbox"><input type="checkbox" checked={draft.confirmations.authorized} onChange={() => setConfirm('authorized')} /><span className="checkbox-visual" /><span>I confirm that I am authorized to submit this society registration application.</span></label>
      </section>
      {error && <p className="reg-global-error" role="alert">{error}</p>}
      <div className="reg-demo-notice"><span className="reg-info-icon">i</span><p>This submission is stored in this browser for demonstration review. It does not create a real application, verify a society or activate an account.</p></div>
      <div className="reg-step-actions"><button className="reg-back-button" type="button" onClick={() => navigateStep(4)}><ArrowLeft size={15} /> Back</button><button className="reg-continue" type="submit">Submit registration <ArrowRight size={16} /></button></div>
    </form>
  </>;
}
