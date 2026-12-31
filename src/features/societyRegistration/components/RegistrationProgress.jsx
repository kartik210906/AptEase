import { Check, LockKeyhole } from 'lucide-react';

export const registrationSteps = [
  { slug: '', label: 'Society information', short: 'Society' },
  { slug: 'contact', label: 'Primary contact', short: 'Contact' },
  { slug: 'structure', label: 'Apartment structure', short: 'Structure' },
  { slug: 'facilities', label: 'Facilities configuration', short: 'Facilities' },
  { slug: 'plan', label: 'Subscription plan', short: 'Plan' },
  { slug: 'review', label: 'Review & submit', short: 'Review' },
];

export default function RegistrationProgress({ currentIndex, onNavigate }) {
  return <div className="registration-progress">
    <div className="progress-heading"><span>REGISTRATION PROGRESS</span><strong>Step {currentIndex + 1} <i>of</i> {registrationSteps.length}</strong></div>
    <div className="progress-track" aria-hidden="true"><span style={{ width: `${((currentIndex + 1) / registrationSteps.length) * 100}%` }} /></div>
    <nav className="progress-steps" aria-label="Registration steps">
      {registrationSteps.map((step, index) => {
        const completed = index < currentIndex;
        const current = index === currentIndex;
        const accessible = index <= currentIndex;
        return <button key={step.slug || 'society'} type="button" className={`progress-step ${current ? 'current' : ''} ${completed ? 'completed' : ''}`} onClick={() => accessible && onNavigate(index)} disabled={!accessible} aria-current={current ? 'step' : undefined}>
          <span className="progress-number">{completed ? <Check size={14} /> : accessible ? String(index + 1).padStart(2, '0') : <LockKeyhole size={11} />}</span>
          <span className="progress-step-label">{step.label}</span>
        </button>;
      })}
    </nav>
    <div className="progress-mobile-label">{registrationSteps[currentIndex].label}</div>
  </div>;
}
