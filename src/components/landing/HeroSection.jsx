import { useRef } from 'react';
import { ArrowDown, ArrowRight } from 'lucide-react';
import { motion } from 'framer-motion';
import { Link } from 'react-router-dom';
import heroImage from '../../assets/hero-residential.png';
import CloudParallax from './CloudParallax.jsx';

export default function HeroSection() {
  const heroRef = useRef(null);
  return <section className="landing-hero" id="top" ref={heroRef}>
    <img className="hero-building-image" src={heroImage} alt="Modern residential apartment buildings at lavender twilight" fetchPriority="high" />
    <div className="hero-image-wash" aria-hidden="true" />
    <CloudParallax target={heroRef} />
    <div className="landing-hero-content">
      <motion.div className="hero-copy-new" initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: .7, ease: 'easeOut' }}>
        <span className="landing-eyebrow"><i /> AptEase · Community living, connected</span>
        <h1>SMARTER LIVING.<br /><em>SEAMLESS</em><br />COMMUNITIES.</h1>
        <p>Everything your residential community needs, connected in one intelligent platform.</p>
      </motion.div>
      <motion.div className="hero-explore-wrap" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: .28, duration: .6 }}>
        <span>Thoughtful tools for the place you call home</span>
        <Link className="hero-register-link" to="/register-society">Register your society <ArrowRight size={15} /></Link>
        <a className="hero-explore-link" href="#ecosystem">Explore AptEase <span><ArrowRight size={17} /></span></a>
      </motion.div>
    </div>
    <a className="hero-scroll-indicator" href="#ecosystem" aria-label="Scroll to AptEase ecosystem"><span>Scroll to discover</span><i><ArrowDown size={14} /></i></a>
  </section>;
}
