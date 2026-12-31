import { useState } from 'react';
import { Link, NavLink } from 'react-router-dom';
import { ArrowLeft, ArrowUp, Bell, CalendarDays, Check, ChevronRight, CircleHelp, FileText, Home, LogOut, MessageCircle, ShieldCheck, Sparkles, UsersRound, Wallet } from 'lucide-react';
import BrandMark from '../components/BrandMark.jsx';
import '../resident-dashboard-refinement.css';
import { residentDashboardData as data } from '../features/resident/dashboardData.js';
import { useResidentState } from '../features/resident/useResidentState.js';

const STORAGE_KEY = 'aptease.resident.ai-chat.v1';
const suggestions = ['When is my maintenance due?', 'How do I invite a visitor?', 'What is happening in the society?', 'How do I book an amenity?'];
const moduleLinks = [['Complaints', FileText, '/resident/complaints'], ['Visitors', ShieldCheck, '/resident/visitors'], ['Maintenance', Wallet, '/resident/maintenance'], ['Amenities', CalendarDays, '/resident/amenities'], ['Community', UsersRound, '/resident/community'], ['AptEase AI', Sparkles, '/resident/ai'], ['Documents', FileText, '/resident/documents']];
function loadMessages() { try { const saved = JSON.parse(localStorage.getItem(STORAGE_KEY)); if (Array.isArray(saved)) return saved; } catch { /* Start a fresh demo conversation. */ } return []; }
function answerFor(question) {
  const text = question.toLowerCase();
  if (text.includes('maintenance') || text.includes('payment') || text.includes('due')) return `Your current maintenance balance is ₹${data.maintenance.due.toLocaleString('en-IN')}. The next due date is shown in Maintenance & payments. The payment action there is a local demo and does not charge money.`;
  if (text.includes('visitor') || text.includes('guest') || text.includes('pass')) return `You can create an entry pass from Visitor management. Add your guest’s name, relationship, visit date and arrival time, then share the pass with them or your society security desk.`;
  if (text.includes('amenit') || text.includes('book') || text.includes('facility')) return `Sky lounge, fitness studio, badminton court and community hall are listed under Amenity booking. Select a facility, date and available time slot to save a reservation in this browser.`;
  if (text.includes('society') || text.includes('announcement') || text.includes('event') || text.includes('community')) return `The latest society update is “${data.announcements[0].title}.” The community hub also lists the ${data.event.name} event at ${data.event.location}.`;
  if (text.includes('complaint') || text.includes('request') || text.includes('repair')) return `You can submit and track requests in Complaint management. Your recent request is “${data.complaints.latest.title}” and its current status is ${data.complaints.latest.status}.`;
  return `I can help with common resident questions about maintenance, visitor passes, amenity bookings, complaints and society updates. Try one of the suggested questions, or open the matching section from your portal navigation.`;
}

export default function ResidentAI() {
  const [messages, setMessages, apiStatus] = useResidentState('ai', STORAGE_KEY, loadMessages);
  const [prompt, setPrompt] = useState('');
  function persist(next) { setMessages(next); try { localStorage.setItem(STORAGE_KEY, JSON.stringify(next)); } catch { /* Keep the current chat usable if storage is blocked. */ } }
  function send(event) {
    event.preventDefault(); const text = prompt.trim(); if (!text) return;
    const now = new Date().toISOString(); const next = [...messages, { role: 'resident', text, time: now }, { role: 'assistant', text: answerFor(text), time: now }];
    persist(next); setPrompt('');
  }
  return <div className="resident-shell complaint-route-shell">
    <aside className="resident-sidebar"><Link to="/" className="wordmark resident-brand"><BrandMark size={30} /><span>Apt<span>Ease</span></span></Link><div className="resident-society"><span className="society-avatar"><Home size={15} /></span><span><strong>{data.user.society}</strong><small>{data.user.tower} · {data.user.flat}</small></span></div><div className="resident-nav-label">YOUR HOME</div><nav className="resident-nav" aria-label="Resident portal modules"><NavLink end to="/resident" className={({ isActive }) => `resident-nav-item ${isActive ? 'active' : ''}`}><Home size={16} /><span>Dashboard</span></NavLink>{moduleLinks.map(([label, Icon, href]) => ['Complaints', 'Visitors', 'Maintenance', 'Amenities', 'Community', 'AptEase AI', 'Documents'].includes(label) ? <NavLink key={label} to={href} className={({ isActive }) => `resident-nav-item ${isActive ? 'active' : ''}`}><Icon size={16} /><span>{label}</span></NavLink> : <a className="resident-nav-item planned" key={label} href={href} aria-disabled="true"><Icon size={16} /><span>{label}</span><span className="planned-dot" /></a>)}</nav><div className="resident-sidebar-bottom"><div className="resident-help"><CircleHelp size={16} /><span>Need a hand?<small>Community support</small></span><ChevronRight size={14} /></div><Link to="/" className="resident-signout"><LogOut size={15} /> Back to AptEase</Link></div></aside>
    <main className="resident-main"><header className="resident-topbar"><div><span className="portal-kicker">RESIDENT PORTAL <span className="demo-pill">{apiStatus === 'connected' ? 'API CONNECTED' : apiStatus === 'offline' ? 'LOCAL CACHE' : 'CONNECTING'}</span></span><p>{data.user.society} <span>·</span> {data.user.tower} / {data.user.flat}</p></div><div className="resident-top-actions"><button className="resident-icon-button" aria-label="Notifications"><Bell size={17} /></button><div className="resident-profile"><span className="resident-avatar">RS</span><span><strong>{data.user.name}</strong><small>{data.user.accountType}</small></span></div></div></header>
      <div className="resident-content complaint-content"><Link className="complaint-back-link" to="/resident"><ArrowLeft size={14} /> Resident dashboard</Link><section className="complaint-page-heading"><div><span className="resident-date">RESIDENT SERVICES</span><h1>AptEase AI</h1><p>Quick answers to common questions about your home and society.</p></div></section>
        <section className="resident-ai-workspace"><header className="resident-ai-intro"><span className="ai-spark"><Sparkles size={17} /></span><div><span>APTEASE RESIDENT ASSISTANT</span><h2>How can I help today?</h2><p>Ask about common portal tasks and Greenview Residency information.</p></div><span className="ai-local-label">LOCAL DEMO</span></header><div className="resident-ai-suggestions" aria-label="Suggested questions">{suggestions.map(item => <button key={item} type="button" onClick={() => setPrompt(item)}>{item}<ChevronRight size={13} /></button>)}</div><div className="resident-ai-messages" aria-live="polite">{messages.length === 0 ? <div className="resident-ai-empty"><MessageCircle size={19} /><p>Start with a question or choose a suggestion above.</p></div> : messages.map((message, index) => <article className={`resident-ai-message ${message.role}`} key={`${message.time}-${index}`}><span>{message.role === 'assistant' ? <Sparkles size={14} /> : 'RS'}</span><div><small>{message.role === 'assistant' ? 'AptEase assistant' : 'You'}</small><p>{message.text}</p></div></article>)}</div><form className="resident-ai-input" onSubmit={send}><label className="sr-only" htmlFor="resident-ai-question">Ask AptEase AI</label><input id="resident-ai-question" value={prompt} onChange={event => setPrompt(event.target.value)} placeholder="Ask about your resident portal…" maxLength={400} /><button type="submit" disabled={!prompt.trim()} aria-label="Send question"><ArrowUp size={17} /></button></form><p className="resident-ai-disclaimer">Answers use the demo information shown in your portal and may not reflect live society records.</p></section>
        <footer className="resident-page-footer"><span>Assistant conversations are saved locally in this browser demo.</span><span>AptEase · Connected living</span></footer>
      </div>
    </main>
  </div>;
}
