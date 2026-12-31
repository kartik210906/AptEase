import { ArrowRight, Building2 } from 'lucide-react';
import { Link } from 'react-router-dom';

export default function SocietyCTA() {
  return <section className="society-cta-section" id="register-society">
    <div className="society-cta-inner"><span className="society-cta-mark"><Building2 size={21} /></span><div><span className="landing-section-kicker">A CALMER WAY TO RUN A COMMUNITY</span><h2>Bring your community<br />closer with AptEase.</h2><p>Get started with a smarter, more connected way to manage your residential community.</p></div><Link to="/register-society" className="society-cta-button">Register your society <ArrowRight size={16} /></Link></div>
  </section>;
}
