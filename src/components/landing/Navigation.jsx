import { useState } from 'react';
import { ArrowRight, Menu, X } from 'lucide-react';
import { Link } from 'react-router-dom';
import BrandMark from '../BrandMark.jsx';

const links = [
  ['Ecosystem', '#ecosystem'],
  ['Capabilities', '#capabilities'],
  ['How it works', '#how-it-works'],
  ['Plans', '#plans'],
];

export default function Navigation() {
  const [open, setOpen] = useState(false);
  const close = () => setOpen(false);
  return <header className="landing-header">
    <Link to="/" className="landing-brand" aria-label="AptEase home"><BrandMark size={36} /><span>Apt<span>Ease</span></span></Link>
    <nav className={`landing-nav ${open ? 'is-open' : ''}`} aria-label="Main navigation">
      {links.map(([label, href]) => <a key={label} href={href} onClick={close}>{label}</a>)}
      <Link className="landing-mobile-link" to="/auth" onClick={close}>Resident login <ArrowRight size={15} /></Link>
    </nav>
    <div className="landing-header-actions"><Link to="/auth" className="landing-login">Resident login</Link><Link className="landing-register" to="/register-society">Register your society <ArrowRight size={15} /></Link></div>
    <button type="button" className="landing-menu-toggle" onClick={() => setOpen(value => !value)} aria-label={open ? 'Close navigation' : 'Open navigation'} aria-expanded={open}>{open ? <X size={20} /> : <Menu size={20} />}</button>
  </header>;
}
