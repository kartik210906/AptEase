import { ArrowRight, Check, Minus } from 'lucide-react';
import { Link } from 'react-router-dom';
import { moduleRows, plans } from '../../features/societyRegistration/data/plans.js';

const freeFeatures = ['Resident complaint submission', 'Complaint tracking', 'Admin complaint management', 'Staff assignment', 'Complaint status updates', 'Resolution records', 'Basic complaint dashboard'];

export default function PricingSection() {
  return <section className="landing-section pricing-section" id="plans">
    <div className="section-intro-row"><div><span className="landing-section-kicker">FOUR WAYS TO GET STARTED</span><h2>A plan for the way<br /><em>your community works.</em></h2></div><p>Start with complaint management or compare the tools available as your community grows. Paid plan pricing is still being finalized.</p></div>
    <div className="landing-plan-grid">{plans.map(plan => <article className={`landing-plan-card ${plan.id === 'professional' ? 'landing-plan-recommended' : ''}`} key={plan.id}>
      {plan.badge && <span className={`landing-plan-badge ${plan.id === 'professional' ? 'recommended' : ''}`}>{plan.badge}</span>}
      <div className="landing-plan-title"><h3>{plan.name}</h3><p>{plan.description}</p></div>
      <div className="landing-plan-price">{plan.priceLabel}<small>{plan.cadence || (plan.id === 'enterprise' ? 'Custom pricing' : '')}</small></div>
      <div className="landing-plan-rule" />
      <span className="landing-plan-includes">{plan.id === 'free' ? 'Complaint management includes' : `${plan.modules.length} included capabilities`}</span>
      <ul>{(plan.id === 'free' ? freeFeatures : plan.modules.map(id => moduleRows.find(row => row.id === id)?.label).filter(Boolean)).map(feature => <li key={feature}><Check size={14} />{feature}</li>)}</ul>
      <Link to="/register-society" className={`landing-plan-action ${plan.id === 'professional' ? 'primary' : ''}`}>{plan.id === 'enterprise' ? 'Discuss your requirements' : 'Register your society'} <ArrowRight size={14} /></Link>
    </article>)}</div>
    <div className="plan-compare-block"><div className="plan-compare-heading"><div><span className="landing-section-kicker">A CLOSER LOOK</span><h3>Compare included modules</h3></div><p>Feature availability follows the centralized AptEase plan configuration.</p></div>
      <div className="plan-compare-scroll"><table className="landing-plan-table"><thead><tr><th scope="col">Capability</th>{plans.map(plan => <th scope="col" key={plan.id}>{plan.name.replace('AptEase ', '')}</th>)}</tr></thead><tbody>{moduleRows.map(module => <tr key={module.id}><th scope="row">{module.label}</th>{plans.map(plan => <td key={plan.id} aria-label={`${module.label}: ${plan.modules.includes(module.id) ? 'included' : 'unavailable'}`}>{plan.modules.includes(module.id) ? <span className="table-included"><Check size={14} /> Included</span> : <span className="table-unavailable"><Minus size={14} /> Unavailable</span>}</td>)}</tr>)}</tbody></table></div>
    </div>
  </section>;
}
