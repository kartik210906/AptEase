import { ArrowRight, Bell, CalendarCheck, Check, FileText, MessageSquareText, Sparkles, UserRound, UsersRound, Wrench } from 'lucide-react';
import { Link } from 'react-router-dom';

export default function ResidentExperience() {
  return <section className="landing-section resident-showcase-section" id="resident-experience">
    <div className="resident-showcase-copy"><span className="landing-section-kicker">A CONNECTED RESIDENT EXPERIENCE</span><h2>Everyday things,<br /><em>easier to take care of.</em></h2><p>From the first visitor approval to the latest society notice, AptEase gives residents one clear place to take part in community life.</p>
      <ul className="resident-showcase-list">
        <li><span><MessageSquareText size={16} /></span>Raise and track a complaint</li>
        <li><span><UsersRound size={16} /></span>Review an expected visitor</li>
        <li><span><CalendarCheck size={16} /></span>Find and book a shared amenity</li>
        <li><span><FileText size={16} /></span>Read notices and society documents</li>
      </ul>
      <Link className="showcase-link" to="/auth/resident">Explore resident access <ArrowRight size={15} /></Link>
    </div>
    <div className="resident-product-window" aria-label="Illustrative AptEase resident portal preview">
      <div className="resident-window-top"><span className="resident-window-brand"><i /> AptEase</span><span className="resident-preview-label">RESIDENT PORTAL · PREVIEW</span><span className="resident-window-user"><UserRound size={14} /></span></div>
      <div className="resident-window-body"><aside className="resident-window-sidebar"><span className="resident-window-logo"><i /></span><i className="active" /><i /><i /><i /><i /></aside>
        <div className="resident-window-content"><div className="resident-window-greeting"><div><small>YOUR COMMUNITY</small><strong>Good morning, resident</strong></div><span><Bell size={15} /></span></div>
          <div className="resident-window-actions"><article><span><MessageSquareText size={15} /></span><strong>New request</strong><small>Track a complaint</small></article><article><span><UsersRound size={15} /></span><strong>Visitor access</strong><small>Review a guest</small></article><article><span><CalendarCheck size={15} /></span><strong>Book amenity</strong><small>Check availability</small></article></div>
          <div className="resident-window-columns"><div className="resident-window-panel"><div className="resident-window-panel-head"><strong>Recent activity</strong><span>View all</span></div><div className="resident-activity-row"><span><Wrench size={14} /></span><div><strong>Common area request</strong><small>Status updated · In progress</small></div><i /></div><div className="resident-activity-row"><span><Check size={14} /></span><div><strong>Visitor approved</strong><small>Expected this afternoon</small></div><i /></div></div><div className="resident-window-sidecard"><span><Sparkles size={16} /></span><small>APTEASE AI</small><strong>Need a hand?</strong><p>Find a helpful answer about your community.</p><div>Ask a question <ArrowRight size={12} /></div></div></div>
          <div className="resident-window-notice"><span><FileText size={14} /></span><div><small>COMMUNITY NOTICE</small><strong>Planned water service update</strong></div><span className="notice-arrow"><ArrowRight size={14} /></span></div>
        </div>
      </div>
    </div>
  </section>;
}
