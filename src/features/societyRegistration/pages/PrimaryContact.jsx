import { useState } from 'react';
import { ArrowLeft, ArrowRight, ContactRound } from 'lucide-react';
import { useOutletContext } from 'react-router-dom';
import Field from '../components/Field.jsx';

const designations = ['Chairperson', 'Secretary', 'Treasurer', 'Society Manager', 'Authorized Representative', 'Other'];
const methods = ['Email', 'Phone call', 'WhatsApp'];

export default function PrimaryContact() {
  const { draft, updateDraft, navigateStep } = useOutletContext();
  const [errors, setErrors] = useState({});
  const contact = draft.contact;
  const set = (key, value) => updateDraft({ contact: { ...contact, [key]: value } });
  const submit = event => {
    event.preventDefault();
    const nextErrors = {};
    if (contact.name.trim().length < 2) nextErrors.name = 'Enter the representative’s full name.';
    if (!/^\S+@\S+\.\S+$/.test(contact.email)) nextErrors.email = 'Enter a valid email address.';
    if (!/^\+?[\d\s()-]{8,18}$/.test(contact.mobile)) nextErrors.mobile = 'Enter a valid mobile number.';
    if (contact.alternate && !/^\+?[\d\s()-]{8,18}$/.test(contact.alternate)) nextErrors.alternate = 'Enter a valid alternate number.';
    if (contact.designation === 'Other' && !contact.otherDesignation.trim()) nextErrors.otherDesignation = 'Enter the representative’s designation.';
    setErrors(nextErrors);
    if (!Object.keys(nextErrors).length) navigateStep(2);
  };

  return <>
    <div className="reg-page-heading"><span className="reg-heading-icon"><ContactRound size={20} /></span><div><span className="reg-kicker">A PERSON WE CAN REACH</span><h1>Primary contact</h1><p>This authorized representative will be the main contact during AptEase onboarding.</p></div></div>
    <form className="reg-form" onSubmit={submit} noValidate>
      <div className="reg-form-section"><div className="reg-section-heading"><h2>Representative details</h2><span>Required details are marked <b>*</b></span></div>
        <div className="reg-form-grid reg-form-grid-two">
          <Field name="contact-name" label="Full name" required error={errors.name}><input id="contact-name" autoComplete="name" value={contact.name} onChange={e => set('name', e.target.value)} placeholder="Representative’s full name" maxLength="100" /></Field>
          <Field name="contact-designation" label="Designation" required><select id="contact-designation" value={contact.designation} onChange={e => set('designation', e.target.value)}>{designations.map(item => <option key={item}>{item}</option>)}</select></Field>
          {contact.designation === 'Other' && <Field name="contact-other-designation" label="Your designation" required error={errors.otherDesignation}><input id="contact-other-designation" value={contact.otherDesignation} onChange={e => set('otherDesignation', e.target.value)} /></Field>}
          <Field name="contact-email" label="Email address" required error={errors.email}><input id="contact-email" type="email" autoComplete="email" value={contact.email} onChange={e => set('email', e.target.value)} placeholder="name@society.org" maxLength="254" /></Field>
          <Field name="contact-mobile" label="Mobile number" required error={errors.mobile}><input id="contact-mobile" type="tel" inputMode="tel" autoComplete="tel" value={contact.mobile} onChange={e => set('mobile', e.target.value)} placeholder="+91 98765 43210" maxLength="18" /></Field>
          <Field name="contact-alternate" label="Alternate contact number" error={errors.alternate} hint="Optional."><input id="contact-alternate" type="tel" inputMode="tel" value={contact.alternate} onChange={e => set('alternate', e.target.value)} placeholder="Optional" maxLength="18" /></Field>
          <Field name="contact-method" label="Preferred communication method" required><select id="contact-method" value={contact.communication} onChange={e => set('communication', e.target.value)}>{methods.map(item => <option key={item}>{item}</option>)}</select></Field>
        </div>
        <div className="reg-info-callout"><span className="reg-info-icon">i</span><p>We’ll use these details for this onboarding demonstration. No phone verification, email delivery or account authentication is performed.</p></div>
      </div>
      <div className="reg-step-actions"><button className="reg-back-button" type="button" onClick={() => navigateStep(0)}><ArrowLeft size={15} /> Back</button><button className="reg-continue" type="submit">Save & continue <ArrowRight size={16} /></button></div>
    </form>
  </>;
}
