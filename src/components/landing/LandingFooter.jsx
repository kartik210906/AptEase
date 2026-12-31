import { ArrowUpRight } from 'lucide-react';
import { Link } from 'react-router-dom';
import BrandMark from '../BrandMark.jsx';

export default function LandingFooter() {
  return <footer className="landing-footer">
    <div className="landing-footer-main"><div className="landing-footer-brand"><Link to="/" className="landing-brand"><BrandMark size={31} /><span>Apt<span>Ease</span></span></Link><p>A considered way to connect the people and everyday work behind residential community life.</p></div>
      <div className="landing-footer-links"><div><span>PORTALS</span><Link to="/auth/resident">Resident portal</Link><Link to="/auth/admin">Society admin</Link><Link to="/super-admin/access">Super Admin demo</Link></div><div><span>EXPLORE</span><a href="#capabilities">Capabilities</a><a href="#how-it-works">How it works</a><a href="#plans">Subscription plans</a></div><div><span>GET STARTED</span><Link to="/register-society">Register your society</Link><Link to="/application-status">Application status</Link><Link to="/auth">Account login <ArrowUpRight size={13} /></Link></div></div>
    </div>
    <div className="landing-footer-bottom"><span>© AptEase · Frontend product preview</span><span>Thoughtfully connected living.</span></div>
  </footer>;
}
