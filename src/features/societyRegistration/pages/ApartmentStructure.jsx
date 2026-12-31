import { useMemo, useState } from 'react';
import { ArrowLeft, ArrowRight, Building2, Plus, Trash2 } from 'lucide-react';
import { useOutletContext } from 'react-router-dom';
import Field from '../components/Field.jsx';

const integer = value => Math.max(0, Number.parseInt(value || 0, 10) || 0);

export default function ApartmentStructure() {
  const { draft, updateDraft, navigateStep } = useOutletContext();
  const [error, setError] = useState('');
  const structure = draft.structure;
  const buildings = structure.buildings || [];
  const residentialTotal = useMemo(() => buildings.reduce((total, building) => total + integer(building.floors) * integer(building.wings) * integer(building.flatsPerFloor), 0), [buildings]);
  const setStructure = patch => updateDraft({ structure: { ...structure, ...patch } });
  const updateBuilding = (index, key, value) => setStructure({ buildings: buildings.map((building, i) => i === index ? { ...building, [key]: value } : building) });
  const setBuildingCount = value => {
    const count = Math.min(30, Math.max(1, integer(value) || 1));
    const next = buildings.slice(0, count);
    while (next.length < count) next.push({ name: `Building ${String.fromCharCode(65 + (next.length % 26))}`, floors: 1, wings: 1, flatsPerFloor: 4 });
    setStructure({ buildings: next });
  };
  const submit = event => {
    event.preventDefault();
    const occupied = integer(structure.occupied);
    const vacant = integer(structure.vacant);
    if (residentialTotal < 1) return setError('Configure at least one residential flat across your buildings.');
    if (occupied + vacant > residentialTotal) return setError(`Occupied and vacant flats add up to ${occupied + vacant}, which is more than the ${residentialTotal} configured residential flats.`);
    if (buildings.some(building => !building.name.trim() || integer(building.floors) < 1 || integer(building.wings) < 1 || integer(building.flatsPerFloor) < 1)) return setError('Each building needs a name and at least one floor, wing and flat per floor.');
    setError('');
    navigateStep(3);
  };

  return <>
    <div className="reg-page-heading"><span className="reg-heading-icon"><Building2 size={20} /></span><div><span className="reg-kicker">THE SHAPE OF YOUR COMMUNITY</span><h1>Apartment structure</h1><p>Configure buildings simply. AptEase will calculate the residential flat total for you.</p></div></div>
    <form className="reg-form" onSubmit={submit} noValidate>
      <div className="reg-form-section"><div className="reg-section-heading"><h2>Buildings & wings</h2><span>Configure each building individually</span></div>
        <Field name="building-count" label="Number of buildings" required hint="Add up to 30 buildings; use the same configuration for each row only when buildings match."><input id="building-count" type="number" inputMode="numeric" min="1" max="30" value={buildings.length} onChange={event => setBuildingCount(event.target.value)} /></Field>
        <div className="building-config-list">{buildings.map((building, index) => <article className="building-config" key={`${index}-${building.name}`}>
          <div className="building-config-heading"><span className="building-config-index">{String(index + 1).padStart(2, '0')}</span><strong>{building.name || `Building ${index + 1}`}</strong>{buildings.length > 1 && <button type="button" className="remove-building" aria-label={`Remove ${building.name}`} onClick={() => setStructure({ buildings: buildings.filter((_, i) => i !== index) })}><Trash2 size={14} /></button>}</div>
          <div className="reg-form-grid reg-form-grid-four">
            <Field name={`building-${index}-name`} label="Building name"><input id={`building-${index}-name`} value={building.name} onChange={e => updateBuilding(index, 'name', e.target.value)} maxLength="80" /></Field>
            <Field name={`building-${index}-floors`} label="Floors"><input id={`building-${index}-floors`} type="number" min="1" value={building.floors} onChange={e => updateBuilding(index, 'floors', e.target.value)} /></Field>
            <Field name={`building-${index}-wings`} label="Wings"><input id={`building-${index}-wings`} type="number" min="1" value={building.wings} onChange={e => updateBuilding(index, 'wings', e.target.value)} /></Field>
            <Field name={`building-${index}-flats`} label="Flats per floor"><input id={`building-${index}-flats`} type="number" min="1" value={building.flatsPerFloor} onChange={e => updateBuilding(index, 'flatsPerFloor', e.target.value)} /></Field>
          </div>
          <div className="building-row-calc"><span>{integer(building.floors)} floors</span><i>×</i><span>{integer(building.wings)} wings</span><i>×</i><span>{integer(building.flatsPerFloor)} flats / floor</span><strong>{integer(building.floors) * integer(building.wings) * integer(building.flatsPerFloor)} flats</strong></div>
        </article>)}</div>
        <button className="add-building-button" type="button" onClick={() => setBuildingCount(buildings.length + 1)} disabled={buildings.length >= 30}><Plus size={15} /> Add a building</button>
      </div>
      <div className="reg-form-section structure-summary-section"><div className="reg-section-heading"><h2>Occupancy overview</h2><span>Live summary</span></div>
        <div className="structure-live-summary"><div><span>Residential flats</span><strong>{residentialTotal.toLocaleString('en-IN')}</strong></div><span className="structure-summary-divider" /><div><span>Buildings</span><strong>{buildings.length}</strong></div><span className="structure-summary-divider" /><div><span>Commercial units</span><strong>{integer(structure.commercialUnits)}</strong></div></div>
        <div className="reg-form-grid reg-form-grid-three structure-unit-inputs">
          <Field name="occupied-flats" label="Occupied flats"><input id="occupied-flats" type="number" min="0" value={structure.occupied} onChange={e => setStructure({ occupied: integer(e.target.value) })} /></Field>
          <Field name="vacant-flats" label="Vacant flats"><input id="vacant-flats" type="number" min="0" value={structure.vacant} onChange={e => setStructure({ vacant: integer(e.target.value) })} /></Field>
          <Field name="commercial-units" label="Commercial units"><input id="commercial-units" type="number" min="0" value={structure.commercialUnits} onChange={e => setStructure({ commercialUnits: integer(e.target.value) })} /></Field>
        </div>
        {error && <p className="reg-global-error" role="alert">{error}</p>}
      </div>
      <div className="reg-step-actions"><button className="reg-back-button" type="button" onClick={() => navigateStep(1)}><ArrowLeft size={15} /> Back</button><button className="reg-continue" type="submit">Save & continue <ArrowRight size={16} /></button></div>
    </form>
  </>;
}
