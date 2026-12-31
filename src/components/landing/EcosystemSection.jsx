import { ArrowUpRight, Building2, ShieldCheck, UsersRound } from 'lucide-react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';

const portals = [
  { id: 'resident', label: '01 / FOR EVERY HOME', title: 'Resident Portal', icon: UsersRound, description: 'One connected place for residents, owners, tenants and authorized family members to take care of everyday society interactions.', link: '/auth/resident', action: 'Resident login', featured: true, tags: ['Requests', 'Visitors', 'Bookings'] },
  { id: 'society-admin', label: '02 / FOR THE COMMITTEE', title: 'Society Admin Portal', icon: Building2, description: 'A clearer way for administrators and management committees to coordinate residents, complaints, visitors, finances and facilities.', link: '/auth/admin', action: 'Society admin login', tags: ['Operations', 'Community', 'Finance'] },
  { id: 'super-admin', label: '03 / FOR APTEASE', title: 'AptEase Super Admin', icon: ShieldCheck, description: 'Platform-level tools for society onboarding, subscription plans and AptEase administration.', link: '/super-admin/access', action: 'Open demo review', tags: ['Onboarding', 'Plans', 'Platform'] },
];

export default function EcosystemSection() {
  return <section className="landing-section ecosystem-section" id="ecosystem">
    <div className="section-intro-row"><div><span className="landing-section-kicker">ONE COMMUNITY, THREE CONNECTED PORTALS</span><h2>An ecosystem built around<br /><em>the way communities live.</em></h2></div><p>From the front door to the society office, everyone has the right tools and a clearer view of what matters.</p></div>
    <div className="ecosystem-grid">{portals.map((portal, index) => {
      const Icon = portal.icon;
      return <motion.article className={`ecosystem-card ${portal.featured ? 'ecosystem-card-featured' : ''}`} key={portal.id} initial={{ opacity: 0, y: 18 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, amount: .2 }} transition={{ delay: index * .08, duration: .45 }}>
        <div className="ecosystem-card-top"><span className="ecosystem-card-icon"><Icon size={20} strokeWidth={1.7} /></span><span className="ecosystem-card-label">{portal.label}</span></div>
        <h3>{portal.title}</h3><p>{portal.description}</p>
        <div className="ecosystem-tags">{portal.tags.map(tag => <span key={tag}>{tag}</span>)}</div>
        <Link className="ecosystem-link" to={portal.link}>{portal.action}<ArrowUpRight size={16} /></Link>
      </motion.article>;
    })}</div>
  </section>;
}
