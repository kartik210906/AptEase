import { ArrowRight, Building2, Check, ClipboardCheck, DoorOpen, Layers3, UsersRound } from 'lucide-react';
import { Link } from 'react-router-dom';

const steps = [
  ['01', 'Register the society', 'A representative starts with the society profile and primary contact.', Building2],
  ['02', 'Configure the community', 'Add buildings, apartment structure and available facilities.', Layers3],
  ['03', 'Review the application', 'AptEase reviews the society details submitted during onboarding.', ClipboardCheck],
  ['04', 'Choose a plan', 'Select the AptEase plan that fits the community’s needs.', Check],
  ['05', 'Set up portal access', 'Residents and society administrators have separate portal experiences.', UsersRound],
  ['06', 'Manage daily life', 'Handle community operations, payments, updates and shared facilities.', DoorOpen],
];

export default function HowItWorks() {
  return <section className="landing-section how-section" id="how-it-works">
    <div className="section-intro-row"><div><span className="landing-section-kicker">FROM ONBOARDING TO EVERYDAY LIFE</span><h2>A clear first step.<br /><em>A connected community.</em></h2></div><p>Society setup starts with the details that shape each community, then brings the right portal experiences into view.</p></div>
    <div className="onboarding-flow">{steps.map(([number, title, description, Icon]) => <article className="onboarding-step" key={number}><div className="onboarding-step-marker"><span>{number}</span><Icon size={17} /></div><div><h3>{title}</h3><p>{description}</p></div></article>)}</div>
    <div className="onboarding-demo-note"><span className="demo-note-icon"><Check size={15} /></span><p><strong>Prototype note</strong> Society submissions, status changes and Super Admin review actions are local frontend demonstrations. They do not activate an account or subscription.</p><Link to="/register-society">Start society registration <ArrowRight size={14} /></Link></div>
  </section>;
}
