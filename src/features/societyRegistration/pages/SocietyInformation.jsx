import { useState } from 'react';
import { ArrowRight, Building2 } from 'lucide-react';
import { useOutletContext } from 'react-router-dom';
import Field from '../components/Field.jsx';

const societyTypes = ['Cooperative Housing Society', 'Apartment Owners Association', 'Residential Complex', 'Gated Community', 'Mixed-use Residential Community', 'Other'];

export default function SocietyInformation() {
  const { draft, updateDraft, navigateStep } = useOutletContext();
  const [errors, setErrors] = useState({});
  const society = draft.society;
  const set = (key, value) => updateDraft({ society: { ...society, [key]: value } });
  const submit = event => {
    event.preventDefault();
    const nextErrors = {};
    for (const [key, label] of [['name', 'Society name'], ['type', 'Society type'], ['address', 'Complete address'], ['city', 'City'], ['state', 'State'], ['pinCode', 'PIN code'], ['country', 'Country'], ['establishedYear', 'Year of establishment']]) {
      if (!String(society[key] || '').trim()) nextErrors[key] = `${label} is required.`;
    }
    if (society.pinCode && !/^\d{6}$/.test(society.pinCode)) nextErrors.pinCode = 'Enter a valid 6-digit PIN code.';
    if (society.establishedYear && (+society.establishedYear < 1800 || +society.establishedYear > new Date().getFullYear())) nextErrors.establishedYear = 'Enter a valid establishment year.';
    if (society.website && !/^https?:\/\//i.test(society.website)) nextErrors.website = 'Include http:// or https:// in the website address.';
    setErrors(nextErrors);
    if (!Object.keys(nextErrors).length) navigateStep(1);
  };

  return <>
    <div className="reg-page-heading"><span className="reg-heading-icon"><Building2 size={20} /></span><div><span className="reg-kicker">LET’S GET TO KNOW YOU</span><h1>Society information</h1><p>Tell us about the community you’re bringing to AptEase.</p></div></div>
    <form className="reg-form" onSubmit={submit} noValidate>
      <div className="reg-form-section"><div className="reg-section-heading"><h2>Community profile</h2><span>Required details are marked <b>*</b></span></div>
        <div className="reg-form-grid">
          <Field name="society-name" label="Society name" required error={errors.name}><input id="society-name" value={society.name} onChange={e => set('name', e.target.value)} placeholder="e.g. Greenview Residency" autoComplete="organization" maxLength="140" /></Field>
          <Field name="society-type" label="Society type" required error={errors.type}><select id="society-type" value={society.type} onChange={e => set('type', e.target.value)}>{societyTypes.map(item => <option key={item}>{item}</option>)}</select></Field>
          <Field name="society-address" label="Complete address" required error={errors.address} hint="Include street, locality and landmark."><textarea id="society-address" rows="3" value={society.address} onChange={e => set('address', e.target.value)} placeholder="Street address, locality, landmark" maxLength="500" /></Field>
          <div className="reg-form-grid reg-form-grid-three">
            <Field name="society-city" label="City" required error={errors.city}><input id="society-city" value={society.city} onChange={e => set('city', e.target.value)} autoComplete="address-level2" maxLength="90" /></Field>
            <Field name="society-state" label="State" required error={errors.state}><input id="society-state" value={society.state} onChange={e => set('state', e.target.value)} autoComplete="address-level1" maxLength="90" /></Field>
            <Field name="society-pin" label="PIN code" required error={errors.pinCode}><input id="society-pin" inputMode="numeric" pattern="[0-9]{6}" value={society.pinCode} onChange={e => set('pinCode', e.target.value.replace(/\D/g, '').slice(0, 6))} autoComplete="postal-code" /></Field>
          </div>
          <div className="reg-form-grid reg-form-grid-two">
            <Field name="society-country" label="Country" required error={errors.country}><input id="society-country" value={society.country} onChange={e => set('country', e.target.value)} autoComplete="country-name" maxLength="90" /></Field>
            <Field name="society-year" label="Year established" required error={errors.establishedYear}><input id="society-year" type="number" min="1800" max={new Date().getFullYear()} value={society.establishedYear} onChange={e => set('establishedYear', e.target.value)} placeholder="e.g. 2008" /></Field>
          </div>
          <div className="reg-form-grid reg-form-grid-two">
            <Field name="society-reg-number" label="Registration number" hint="Optional. Leave blank if your society does not have one."><input id="society-reg-number" value={society.registrationNumber} onChange={e => set('registrationNumber', e.target.value)} placeholder="Optional" maxLength="90" /></Field>
            <Field name="society-website" label="Society website" error={errors.website} hint="Optional."><input id="society-website" type="url" value={society.website} onChange={e => set('website', e.target.value)} placeholder="https://example.org" maxLength="200" /></Field>
          </div>
          <Field name="society-description" label="A little about your community" hint="Optional · A sentence or two helps us understand your community."><textarea id="society-description" rows="3" value={society.description} onChange={e => set('description', e.target.value)} maxLength="600" placeholder="Share a short description" /></Field>
        </div>
      </div>
      <div className="reg-step-actions"><span className="reg-form-note">You can edit these details before submitting.</span><button className="reg-continue" type="submit">Save & continue <ArrowRight size={16} /></button></div>
    </form>
  </>;
}
