import { Link, useLocation, useNavigate } from 'react-router-dom';
import { ArrowRight, Check, ClipboardCheck, Copy, ShieldCheck } from 'lucide-react';
import { useState } from 'react';
import BrandMark from '../../../components/BrandMark.jsx';
import { planById } from '../data/plans.js';
import { listApplications } from '../services/applicationStore.js';

export default function RegistrationSubmitted() {
  const location = useLocation();
  const navigate = useNavigate();
  const [copied, setCopied] = useState(false);
  const application = location.state?.application || listApplications()[0];
  if (!application) return <main className="registration-result-page"><div className="registration-result-card"><h1>No submitted application</h1><p>Complete the society registration steps before viewing a submission summary.</p><Link to="/register-society" className="reg-continue">Start registration <ArrowRight size={15} /></Link></div></main>;
  const plan = planById(application.data.plan.id);
  const copyReference = async () => {
    try { await navigator.clipboard.writeText(application.id); setCopied(true); window.setTimeout(() => setCopied(false), 1600); }
    catch { setCopied(false); }
  };

  return <main className="registration-result-page"><div className="registration-result-card submitted-result-card">
    <Link to="/" className="wordmark result-brand"><BrandMark size={29} /><span>Apt<span>Ease</span></span></Link>
    <div className="result-status-icon"><Check size={24} /></div><span className="reg-kicker">FRONTEND DEMONSTRATION SUBMISSION</span><h1>Registration submitted</h1><p className="result-lead">Your society details have been saved to this browser’s demonstration application list.</p>
    <div className="application-reference"><span><small>DEMO APPLICATION REFERENCE</small><strong>{application.id}</strong></span><button type="button" onClick={copyReference} aria-label="Copy application reference">{copied ? <Check size={15} /> : <Copy size={15} />}{copied ? 'Copied' : 'Copy'}</button></div>
    <div className="result-state-line"><span className="result-state-icon"><ClipboardCheck size={16} /></span><span><small>APPLICATION STATUS</small><strong>Pending review <i>·</i> Submitted</strong></span><span className="result-state-chip">DEMO</span></div>
    <div className="result-summary-grid"><div><small>SOCIETY</small><strong>{application.data.society.name}</strong></div><div><small>SELECTED PLAN</small><strong>{plan.name}</strong><span>{plan.priceLabel}</span></div></div>
    <div className="result-next-steps"><h2>What happens next</h2><ol><li><span>01</span><p>AptEase will review the society information in this local demonstration.</p></li><li><span>02</span><p>Additional information may be requested by the demonstration reviewer.</p></li><li><span>03</span><p>After demo approval, society administration access can be prepared in a future stage.</p></li><li><span>04</span><p>Residents can be invited after the society setup flow is available.</p></li></ol></div>
    <div className="result-demo-note"><ShieldCheck size={15} /><p>No real review, verification, account activation or resident invitations have taken place.</p></div>
    <div className="result-actions"><button className="result-secondary-action" type="button" onClick={() => navigate(`/application-status?ref=${encodeURIComponent(application.id)}`)}>View application status <ArrowRight size={15} /></button><Link className="result-home-link" to="/">Back to AptEase</Link></div>
  </div></main>;
}
