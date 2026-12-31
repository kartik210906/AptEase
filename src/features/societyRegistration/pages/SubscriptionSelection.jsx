import { ArrowLeft, ArrowRight, Check, CircleHelp, LockKeyhole, Sparkles } from 'lucide-react';
import { useOutletContext } from 'react-router-dom';
import { moduleRows, planById, plans } from '../data/plans.js';

export default function SubscriptionSelection() {
  const { draft, updateDraft, navigateStep } = useOutletContext();
  const selected = planById(draft.plan.id);
  const setPlan = patch => updateDraft({ plan: { ...draft.plan, ...patch } });
  const choose = event => {
    event.preventDefault();
    navigateStep(5);
  };

  return <>
    <div className="reg-page-heading"><span className="reg-heading-icon"><Sparkles size={20} /></span><div><span className="reg-kicker">A PLAN THAT FITS YOUR COMMUNITY</span><h1>Choose your plan</h1><p>Start with the tools you need today. You can review the plan selection before submission.</p></div></div>
    <form className="reg-form" onSubmit={choose}>
      <div className="billing-choice" role="group" aria-label="Billing cycle for paid plans"><span>Billing preference for paid plans</span><div><button type="button" className={draft.plan.billing === 'monthly' ? 'active' : ''} aria-pressed={draft.plan.billing === 'monthly'} onClick={() => setPlan({ billing: 'monthly' })}>Monthly</button><button type="button" className={draft.plan.billing === 'annual' ? 'active' : ''} aria-pressed={draft.plan.billing === 'annual'} onClick={() => setPlan({ billing: 'annual' })}>Annual</button></div></div>
      <div className="plan-selection-grid">{plans.map(plan => {
        const active = selected.id === plan.id;
        return <label key={plan.id} className={`registration-plan-card ${active ? 'selected' : ''} ${plan.id === 'professional' ? 'recommended' : ''}`}>
          <input type="radio" name="society-plan" value={plan.id} checked={active} onChange={() => setPlan({ id: plan.id })} />
          {plan.badge && <span className={`plan-badge ${plan.id === 'professional' ? 'recommended-badge' : ''}`}>{plan.badge}</span>}
          <span className="plan-card-header"><span><strong>{plan.name}</strong><small>{plan.description}</small></span><span className="plan-radio"><i /></span></span>
          <span className={`plan-price ${plan.id !== 'free' ? 'no-price' : ''}`}>{plan.priceLabel}<small>{plan.cadence}</small></span>
          <span className="plan-card-rule" />
          <span className="plan-include-count">{plan.modules.length} included capabilities</span>
          <span className="plan-feature-list">{plan.modules.slice(0, 6).map(module => <span key={module}><Check size={12} /> {moduleRows.find(row => row.id === module)?.label}</span>)}{plan.modules.length > 6 && <span className="more-features">+ {plan.modules.length - 6} more in comparison</span>}</span>
          {plan.id === 'free' && <span className="free-plan-note"><LockKeyhole size={12} /> Limited to complaint management</span>}
          {plan.id === 'enterprise' && <span className="enterprise-contact"><CircleHelp size={12} /> No checkout — pricing is arranged directly</span>}
          <span className="plan-select-indicator">{active ? <><Check size={13} /> Selected</> : 'Select plan'}</span>
        </label>;
      })}</div>
      <section className="plan-comparison-section"><div className="reg-section-heading"><div><h2>Plan comparison</h2><p>See which capabilities are included at each level.</p></div><span>4 plans · No hidden pricing</span></div>
        <div className="plan-comparison-wrap"><table className="plan-comparison"><thead><tr><th scope="col">Capability</th>{plans.map(plan => <th scope="col" key={plan.id} className={selected.id === plan.id ? 'current-plan-col' : ''}>{plan.name.replace('AptEase ', '')}</th>)}</tr></thead><tbody>{moduleRows.map(row => <tr key={row.id}><th scope="row">{row.label}</th>{plans.map(plan => <td key={plan.id} className={selected.id === plan.id ? 'current-plan-col' : ''}>{plan.modules.includes(row.id) ? <span className="comparison-included"><Check size={13} /> Included</span> : <span className="comparison-locked"><LockKeyhole size={11} /> Unavailable</span>}</td>)}</tr>)}</tbody></table></div>
      </section>
      <div className="plan-selected-summary"><span className="summary-selected-icon"><Check size={15} /></span><span><small>YOUR SELECTION</small><strong>{selected.name} <i>·</i> {selected.priceLabel} {selected.id !== 'free' && `· ${draft.plan.billing} billing preference`}</strong></span></div>
      <div className="reg-step-actions"><button className="reg-back-button" type="button" onClick={() => navigateStep(3)}><ArrowLeft size={15} /> Back</button><button className="reg-continue" type="submit">Review registration <ArrowRight size={16} /></button></div>
    </form>
  </>;
}
