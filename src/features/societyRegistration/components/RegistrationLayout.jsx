import { useMemo, useState } from 'react';
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { ArrowLeft, Save, ShieldCheck } from 'lucide-react';
import { AnimatePresence, motion } from 'framer-motion';
import BrandMark from '../../../components/BrandMark.jsx';
import { readDraft, writeDraft } from '../services/applicationStore.js';
import RegistrationProgress, { registrationSteps } from './RegistrationProgress.jsx';

export default function RegistrationLayout() {
  const location = useLocation();
  const navigate = useNavigate();
  const [draft, setDraft] = useState(readDraft);
  const currentIndex = useMemo(() => {
    const section = location.pathname.split('/')[2] || '';
    return Math.max(0, registrationSteps.findIndex(step => step.slug === section));
  }, [location.pathname]);
  const [savedAt, setSavedAt] = useState(() => localStorage.getItem('ae_society_registration_draft_v1') ? 'Draft restored from this browser' : 'Draft saves automatically');

  const updateDraft = patch => {
    const next = typeof patch === 'function' ? patch(draft) : { ...draft, ...patch };
    setDraft(next);
    writeDraft(next);
    setSavedAt('Saved on this device');
  };
  const navigateStep = index => navigate(`/register-society${registrationSteps[index].slug ? `/${registrationSteps[index].slug}` : ''}`);
  const context = { draft, updateDraft, currentIndex, navigateStep };

  return <div className="registration-shell">
    <header className="registration-header">
      <Link to="/" className="wordmark registration-brand"><BrandMark size={30} /><span>Apt<span>Ease</span></span></Link>
      <div className="registration-header-center"><span className="onboarding-icon"><ShieldCheck size={15} /></span><span>Society onboarding <small>FRONTEND DEMONSTRATION</small></span></div>
      <Link className="registration-exit" to="/"><ArrowLeft size={14} /> Exit registration</Link>
    </header>
    <div className="registration-body">
      <aside className="registration-side">
        <div className="registration-side-intro"><span className="reg-kicker">APT EASE FOR COMMUNITIES</span><h2>Bring your<br /><em>community</em><br />closer.</h2><p>A few thoughtful steps to get your society ready for AptEase.</p></div>
        <RegistrationProgress currentIndex={currentIndex} onNavigate={navigateStep} />
        <div className="registration-save-status"><span className="save-indicator"><Save size={13} /></span><span><strong>{savedAt}</strong><small>Prototype persistence · This browser only</small></span></div>
        <div className="registration-side-glow" />
      </aside>
      <main className="registration-main">
        <div className="registration-main-inner">
          <div className="registration-step-top"><span>STEP {String(currentIndex + 1).padStart(2, '0')} <i>/ 06</i></span><span className="step-edit-note">Your information stays editable until submission</span></div>
          <AnimatePresence mode="wait" initial={false}>
            <motion.div key={location.pathname} initial={{ opacity: 0, y: 9 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -7 }} transition={{ duration: .22 }}>
              <Outlet context={context} />
            </motion.div>
          </AnimatePresence>
        </div>
      </main>
    </div>
  </div>;
}
