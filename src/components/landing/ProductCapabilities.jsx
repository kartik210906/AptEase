import { useState } from 'react';
import { motion } from 'framer-motion';
import { Activity, ArrowRight, BarChart3, Bell, BookOpen, CalendarCheck, Check, CircleHelp, ClipboardList, CreditCard, FileText, Sparkles, UsersRound, Wallet, Wrench } from 'lucide-react';

const categories = [
  { id: 'operations', label: 'Community operations', eyebrow: '01 / KEEP DAILY LIFE MOVING', title: 'The everyday, handled together.', copy: 'Bring resident requests, visitor arrivals and shared spaces into one clear rhythm.', modules: [
    ['Complaint Management', 'Raise, assign and follow each request through to its resolution.', ClipboardList],
    ['Visitor Management', 'Share visitor details and keep entry approvals easy to follow.', UsersRound],
    ['Amenity Booking', 'Make shared facilities easier to find and reserve.', CalendarCheck],
  ] },
  { id: 'finance', label: 'Financial management', eyebrow: '02 / KEEP THE NUMBERS CLEAR', title: 'Community finances, in view.', copy: 'Give residents a straightforward place to check maintenance and payments while the committee keeps records together.', modules: [
    ['Maintenance & Payments', 'View maintenance dues and keep payment activity organized.', Wallet],
  ] },
  { id: 'engagement', label: 'Community engagement', eyebrow: '03 / MAKE ROOM FOR CONNECTION', title: 'A little closer, every day.', copy: 'Keep updates and shared community life easy to discover, from a notice to the next gathering.', modules: [
    ['Community Hub', 'A shared space for useful conversations and community updates.', UsersRound],
    ['Announcements and Events', 'Keep residents informed about notices and upcoming events.', Bell],
  ] },
  { id: 'intelligence', label: 'Intelligent assistance', eyebrow: '04 / GET A HELPFUL START', title: 'AptEase AI, when you need a hand.', copy: 'A conversational assistant can help residents find answers and navigate common community tasks.', modules: [
    ['AptEase AI', 'Ask a question and get help finding the right next step.', Sparkles],
  ] },
  { id: 'information', label: 'Society information', eyebrow: '05 / KEEP IMPORTANT THINGS CLOSE', title: 'The details that keep a society clear.', copy: 'Bring society documents and day-to-day summaries into a more organized view.', modules: [
    ['Document Centre', 'Keep important society documents easier to find.', FileText],
    ['Smart Dashboard', 'Bring key society information together in one view.', BarChart3],
  ] },
];

function CapabilityPreview({ type }) {
  return <div className={`capability-preview capability-preview-${type}`} aria-label="Illustrative AptEase product preview">
    <div className="preview-window-bar"><span className="preview-window-brand"><i /> AptEase <small>PRODUCT PREVIEW</small></span><span className="preview-window-dots"><i /><i /><i /></span></div>
    {type === 'operations' && <div className="preview-ticket-list"><div className="preview-ticket-head"><div><small>COMMUNITY OPERATIONS</small><strong>Requests & shared spaces</strong></div><span className="preview-circle-icon"><Activity size={15} /></span></div><div className="preview-ticket"><span className="preview-mini-icon"><Wrench size={15} /></span><span><small>COMPLAINT · COMMON AREA</small><strong>Lobby light needs attention</strong></span><i className="preview-state">In progress</i></div><div className="preview-ticket"><span className="preview-mini-icon"><UsersRound size={15} /></span><span><small>VISITOR APPROVAL</small><strong>Guest visit · 4:30 PM</strong></span><Check size={16} className="preview-check" /></div><div className="preview-booking-line"><CalendarCheck size={15} /><span>Amenity booking</span><strong>View schedule <ArrowRight size={13} /></strong></div></div>}
    {type === 'finance' && <div className="preview-invoice"><div className="preview-ticket-head"><div><small>MAINTENANCE & PAYMENTS</small><strong>Monthly maintenance</strong></div><span className="preview-circle-icon"><CreditCard size={15} /></span></div><div className="invoice-amount">₹ 4,800 <span>Current bill</span></div><div className="invoice-progress"><i /></div><div className="invoice-foot"><span><small>DUE DATE</small><strong>View payment details</strong></span><span className="invoice-status">Payment record</span></div></div>}
    {type === 'engagement' && <div className="preview-notices"><div className="preview-ticket-head"><div><small>COMMUNITY ENGAGEMENT</small><strong>From your community</strong></div><span className="preview-circle-icon"><Bell size={15} /></span></div><article><span className="notice-type">ANNOUNCEMENT</span><strong>Water tank cleaning</strong><p>Service update for the community · Tomorrow</p></article><article><span className="notice-type notice-event">UPCOMING EVENT</span><strong>Community gathering</strong><p>Details and timing shared by your society</p></article></div>}
    {type === 'intelligence' && <div className="preview-ai"><div className="preview-ai-head"><span><Sparkles size={17} /></span><div><small>APTEASE AI</small><strong>A helpful place to start</strong></div></div><div className="ai-question"><small>YOU ASKED</small><p>How do I reserve a shared amenity?</p></div><div className="ai-answer"><span><Sparkles size={13} /></span><p>Open Amenity Booking to check availability and choose a time for your community space.</p></div><div className="ai-input-mock">Ask a question <ArrowRight size={14} /></div></div>}
    {type === 'information' && <div className="preview-documents"><div className="preview-ticket-head"><div><small>SOCIETY INFORMATION</small><strong>Essentials at a glance</strong></div><span className="preview-circle-icon"><BookOpen size={15} /></span></div><div className="document-preview-row"><span><FileText size={15} /></span><div><strong>Community handbook</strong><small>Document Centre</small></div><ArrowRight size={14} /></div><div className="document-preview-row"><span><BarChart3 size={15} /></span><div><strong>Society overview</strong><small>Smart Dashboard</small></div><ArrowRight size={14} /></div><div className="preview-dashboard-line"><i /><i /><i /><i /><span>Society information, together</span></div></div>}
  </div>;
}

export default function ProductCapabilities() {
  const [activeId, setActiveId] = useState(categories[0].id);
  const active = categories.find(category => category.id === activeId) || categories[0];
  return <section className="landing-section capabilities-section" id="capabilities">
    <div className="section-intro-row"><div><span className="landing-section-kicker">EVERYDAY COMMUNITY LIFE, CONNECTED</span><h2>Everything your community needs,<br /><em>in a more useful order.</em></h2></div><p>AptEase brings related work together, so people can move from a question to the next useful action.</p></div>
    <div className="capability-explorer">
      <div className="capability-tabs" role="tablist" aria-label="AptEase capability categories">{categories.map((category, index) => <button type="button" key={category.id} role="tab" aria-selected={category.id === activeId} aria-controls="capability-panel" id={`capability-tab-${category.id}`} className={category.id === activeId ? 'active' : ''} onClick={() => setActiveId(category.id)}><span>0{index + 1}</span>{category.label}<ArrowRight size={15} /></button>)}</div>
      <motion.div className="capability-detail" id="capability-panel" role="tabpanel" aria-labelledby={`capability-tab-${active.id}`} key={active.id} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: .28 }}>
        <div className="capability-copy"><span className="landing-section-kicker">{active.eyebrow}</span><h3>{active.title}</h3><p>{active.copy}</p><div className="capability-module-list">{active.modules.map(([name, description, Icon]) => <article key={name}><span><Icon size={17} /></span><div><strong>{name}</strong><small>{description}</small></div></article>)}</div></div>
        <CapabilityPreview type={active.id} />
      </motion.div>
    </div>
    <div className="capability-scope-note"><CircleHelp size={15} /><span>Shown modules follow the current AptEase product scope and subscription plan configuration.</span></div>
  </section>;
}
