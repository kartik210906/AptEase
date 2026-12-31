import { ArrowLeft, Building2, ClipboardList, Sparkles, UsersRound } from 'lucide-react';
import { Link } from 'react-router-dom';

export default function PortalPreview({ role }) {
  return (
    <main className="preview-page">
      <Link className="back-link" to="/"><ArrowLeft size={16} /> Back to AptEase</Link>
      <div className="preview-panel">
        <div className="brand-mark"><Building2 size={21} /></div>
        <span className="eyebrow"><Sparkles size={13} /> PRODUCT EXPERIENCE</span>
        <h1>{role}</h1>
        <p>{role === 'AptEase Super Admin' ? 'Review society registrations submitted through the local onboarding demonstration.' : 'Complaint management is available in this society workspace. Other administration modules remain in development.'}</p>
        {role === 'Society Admin' && <><Link className="button" to="/admin/complaints"><ClipboardList size={16} /> Open complaint management</Link><Link className="button" to="/admin/visitors"><UsersRound size={16} /> Open visitor management</Link></>}
        {role === 'AptEase Super Admin' && <Link className="button" to="/super-admin/applications">Open society applications <ArrowLeft className="rotate-icon" size={16} /></Link>}
        <Link className="button button-secondary" to="/">Explore AptEase <ArrowLeft className="rotate-icon" size={16} /></Link>
      </div>
    </main>
  );
}
