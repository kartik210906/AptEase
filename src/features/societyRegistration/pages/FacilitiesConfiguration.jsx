import { useState } from 'react';
import { ArrowLeft, ArrowRight, Dumbbell, Waves, UsersRound, PartyPopper, CarFront, Trophy, Trees, BedDouble, Plus, X, CalendarClock } from 'lucide-react';
import { useOutletContext } from 'react-router-dom';
import Field from '../components/Field.jsx';

const facilityOptions = [
  { id: 'gym', name: 'Gym', Icon: Dumbbell, description: 'Fitness and workout area' },
  { id: 'pool', name: 'Swimming Pool', Icon: Waves, description: 'Indoor or outdoor pool' },
  { id: 'clubhouse', name: 'Clubhouse', Icon: UsersRound, description: 'Shared community space' },
  { id: 'party-hall', name: 'Party Hall', Icon: PartyPopper, description: 'Celebrations and gatherings' },
  { id: 'parking', name: 'Parking', Icon: CarFront, description: 'Resident and visitor parking' },
  { id: 'sports', name: 'Sports Facilities', Icon: Trophy, description: 'Courts and play areas' },
  { id: 'garden', name: 'Garden', Icon: Trees, description: 'Landscaped outdoor space' },
  { id: 'guest-rooms', name: 'Guest Rooms', Icon: BedDouble, description: 'Short-stay visitor rooms' },
];

const freshFacility = option => ({ id: option.id, name: option.name, description: option.description, availability: 'Available', hours: '', capacity: '', bookingRequired: false, notes: '' });

export default function FacilitiesConfiguration() {
  const { draft, updateDraft, navigateStep } = useOutletContext();
  const [customName, setCustomName] = useState('');
  const [error, setError] = useState('');
  const selected = draft.facilities || [];
  const custom = draft.customFacilities || [];
  const allOptions = [...facilityOptions, ...custom.map(item => ({ id: item.id, name: item.name, Icon: CalendarClock, description: 'Custom community facility', custom: true }))];
  const toggleFacility = option => {
    const has = selected.some(item => item.id === option.id);
    updateDraft({ facilities: has ? selected.filter(item => item.id !== option.id) : [...selected, freshFacility(option)] });
  };
  const updateFacility = (id, key, value) => updateDraft({ facilities: selected.map(item => item.id === id ? { ...item, [key]: value } : item) });
  const addCustom = () => {
    const name = customName.trim();
    if (!name) return;
    const id = `custom-${Date.now()}`;
    const option = { id, name, description: 'Custom community facility' };
    updateDraft({ customFacilities: [...custom, option], facilities: [...selected, freshFacility(option)] });
    setCustomName('');
  };
  const removeFacility = id => updateDraft({
    customFacilities: custom.filter(item => item.id !== id),
    facilities: selected.filter(item => item.id !== id),
  });
  const submit = event => {
    event.preventDefault();
    if (selected.some(item => !item.name.trim())) return setError('Every selected facility needs a name.');
    setError('');
    navigateStep(4);
  };

  return <>
    <div className="reg-page-heading"><span className="reg-heading-icon"><Waves size={20} /></span><div><span className="reg-kicker">THE SPACES YOU SHARE</span><h1>Your facilities</h1><p>Choose what’s available in your community. You can adjust these settings later.</p></div></div>
    <form className="reg-form" onSubmit={submit} noValidate>
      <div className="reg-form-section"><div className="reg-section-heading"><h2>Available facilities</h2><span>{selected.length} selected</span></div>
        <div className="facility-picker-grid">{allOptions.map(option => {
          const active = selected.some(item => item.id === option.id);
          const Icon = option.Icon || CalendarClock;
          return <button type="button" key={option.id} className={`facility-choice ${active ? 'selected' : ''}`} onClick={() => toggleFacility(option)} aria-pressed={active}>
            <span className="facility-choice-icon"><Icon size={18} /></span><span className="facility-choice-copy"><strong>{option.name}</strong><small>{option.description}</small></span><span className="facility-check">{active && <span>✓</span>}</span>
          </button>;
        })}</div>
        <div className="custom-facility-form">
          <label htmlFor="custom-facility">Add a custom facility</label><div><input id="custom-facility" value={customName} onChange={e => setCustomName(e.target.value)} placeholder="e.g. Yoga studio" maxLength="80" /><button type="button" className="add-building-button" onClick={addCustom} disabled={!customName.trim()}><Plus size={15} /> Add</button></div>
        </div>
      </div>
      {selected.length > 0 && <div className="reg-form-section selected-facilities-section"><div className="reg-section-heading"><h2>Configure selected facilities</h2><span>Basic details only</span></div>
        <div className="facility-config-list">{selected.map(item => <article className="facility-config" key={item.id}>
          <div className="facility-config-top"><div><span className="reg-kicker">FACILITY</span><h3>{item.name}</h3></div><select aria-label={`${item.name} availability`} value={item.availability} onChange={e => updateFacility(item.id, 'availability', e.target.value)}><option>Available</option><option>Temporarily unavailable</option><option>Seasonal</option></select><button type="button" className="facility-remove-button" onClick={() => removeFacility(item.id)} aria-label={`Remove ${item.name}`} title={`Remove ${item.name}`}><X size={16} /><span>Remove</span></button></div>
          <div className="reg-form-grid reg-form-grid-two"><Field name={`${item.id}-description`} label="Description"><input id={`${item.id}-description`} value={item.description} onChange={e => updateFacility(item.id, 'description', e.target.value)} maxLength="180" /></Field><Field name={`${item.id}-hours`} label="Operating hours" hint="Optional."><input id={`${item.id}-hours`} value={item.hours} onChange={e => updateFacility(item.id, 'hours', e.target.value)} placeholder="e.g. 6:00 AM – 10:00 PM" maxLength="80" /></Field><Field name={`${item.id}-capacity`} label="Capacity" hint="Optional."><input id={`${item.id}-capacity`} type="number" min="0" value={item.capacity} onChange={e => updateFacility(item.id, 'capacity', e.target.value)} placeholder="People or spaces" /></Field><Field name={`${item.id}-notes`} label="Additional notes" hint="Optional."><input id={`${item.id}-notes`} value={item.notes} onChange={e => updateFacility(item.id, 'notes', e.target.value)} maxLength="180" /></Field></div>
          <label className="reg-checkbox facility-booking-toggle"><input type="checkbox" checked={item.bookingRequired} onChange={e => updateFacility(item.id, 'bookingRequired', e.target.checked)} /><span className="checkbox-visual" /><span>Booking required for this facility</span></label>
        </article>)}</div>
      </div>}
      {error && <p className="reg-global-error" role="alert">{error}</p>}
      <div className="reg-step-actions"><button className="reg-back-button" type="button" onClick={() => navigateStep(2)}><ArrowLeft size={15} /> Back</button><button className="reg-continue" type="submit">Save & continue <ArrowRight size={16} /></button></div>
    </form>
  </>;
}
