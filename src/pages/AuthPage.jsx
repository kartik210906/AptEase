import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, ArrowRight, Eye, EyeOff, ShieldCheck, UserRound, CheckCircle2, KeyRound } from 'lucide-react';
import { loginAccount, registerAccount, requestPasswordReset, resetPassword, saveSession } from '../lib/authApi.js';
import BrandMark from '../components/BrandMark.jsx';

const roleOptions = [
  { id: 'resident', apiRole: 'resident', title: 'Resident', description: 'Your home, community and everyday services.', Icon: UserRound, canRegister: true },
  { id: 'admin', apiRole: 'society_admin', title: 'Society Admin', description: 'Tools for the people who keep a community running.', Icon: ShieldCheck, canRegister: true },
  { id: 'super_admin', apiRole: 'super_admin', title: 'Super Admin', description: 'AptEase platform administration and society access.', Icon: ShieldCheck, canRegister: false },
];

const portalFor = { resident: '/resident', society_admin: '/admin', super_admin: '/superadmin' };

export default function AuthPage() {
  const { role: routeRole } = useParams();
  const navigate = useNavigate();
  const [mode, setMode] = useState('login');
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [complete, setComplete] = useState(null);
  const [resetResult, setResetResult] = useState(null);
  const role = roleOptions.find(item => item.id === routeRole);

  const onSubmit = async event => {
    event.preventDefault();
    setError('');
    setBusy(true);
    const formData = new FormData(event.currentTarget);
    try {
      if (mode === 'forgot') {
        setResetResult(await requestPasswordReset(String(formData.get('email') || '').trim().toLowerCase()));
        return;
      }
      if (mode === 'reset') {
        await resetPassword(String(formData.get('reset-token') || '').trim(), String(formData.get('password') || ''));
        setMode('login');
        setResetResult(null);
        return;
      }
      const values = {
        role: role.apiRole,
        email: String(formData.get('email') || '').trim().toLowerCase(),
        password: String(formData.get('password') || ''),
        ...(mode === 'register' ? { name: String(formData.get('name') || '').trim() } : {}),
        ...(formData.get('society-id') ? { society_id: Number(formData.get('society-id')) } : {}),
      };
      const result = mode === 'register' ? await registerAccount(values) : await loginAccount(values);
      if (result.access_token) saveSession(result);
      setComplete({ ...result.user, pending_approval: Boolean(result.pending_approval), role: result.user?.role || role.apiRole });
    } catch (requestError) {
      setError(requestError.message || 'Something went wrong. Please try again.');
    } finally {
      setBusy(false);
    }
  };

  if (!role) return <main className="auth-page">
    <Link className="auth-back" to="/"><ArrowLeft size={15} /> Back to AptEase</Link>
    <div className="auth-wrap role-picker">
      <Link to="/" className="wordmark auth-wordmark"><BrandMark /><span>Apt<span>Ease</span></span></Link>
      <span className="eyebrow auth-eyebrow">YOUR COMMUNITY, CONNECTED</span>
      <h1>Welcome to AptEase.</h1>
      <p className="auth-subtitle">Choose your space to log in or create an account.</p>
      <div className="role-options">
        {roleOptions.map(({ id, title, description, Icon }) => <Link className="role-option" to={`/auth/${id}`} key={id}>
          <span className="role-option-icon"><Icon size={19} /></span>
          <span className="role-option-copy"><strong>{title}</strong><small>{description}</small></span>
          <ArrowRight className="role-option-arrow" size={17} />
        </Link>)}
      </div>
      <p className="auth-footnote">Access is checked by AptEase FastAPI on every protected request. Society access requires an approved membership.</p>
    </div>
  </main>;

  if (complete) return <main className="auth-page">
    <Link className="auth-back" to="/"><ArrowLeft size={15} /> Back to AptEase</Link>
    <section className="auth-wrap auth-card auth-complete">
      <span className="complete-icon"><CheckCircle2 size={25} /></span>
      <span className="eyebrow auth-eyebrow">{complete.pending_approval ? 'APPROVAL REQUIRED' : mode === 'register' ? 'ACCOUNT CREATED' : 'SIGNED IN'}</span>
      <h1>{complete.pending_approval ? 'Request received.' : mode === 'register' ? `Welcome, ${complete.name.split(' ')[0]}.` : `Welcome back, ${complete.name.split(' ')[0]}.`}</h1>
      <p className="auth-subtitle">{complete.pending_approval ? 'AptEase Super Admin must approve this Society Admin membership before portal access is enabled.' : `Your ${role.title.toLowerCase()} session is verified by AptEase.`}</p>
      <button className="button auth-submit" onClick={() => navigate(complete.pending_approval ? '/' : portalFor[complete.role] || '/')}>{complete.pending_approval ? 'Back to AptEase' : `Continue to ${role.title}`} <ArrowRight size={16} /></button>
    </section>
  </main>;

  const resetMode = mode === 'forgot' || mode === 'reset';
  const title = mode === 'forgot' ? 'Reset your password.' : mode === 'reset' ? 'Choose a new password.' : mode === 'login' ? 'Good to see you.' : 'Make yourself at home.';

  return <main className="auth-page">
    <Link className="auth-back" to="/auth"><ArrowLeft size={15} /> Choose another account type</Link>
    <section className="auth-wrap auth-card">
      <Link to="/" className="wordmark auth-wordmark"><BrandMark /><span>Apt<span>Ease</span></span></Link>
      <div className="auth-role-label"><span className="auth-role-icon">{role.id === 'resident' ? <UserRound size={15} /> : <ShieldCheck size={15} />}</span>{role.title} account</div>
      <h1>{title}</h1>
      <p className="auth-subtitle">{mode === 'forgot' ? 'We’ll prepare a secure password reset token for your account.' : mode === 'reset' ? 'Reset tokens expire and can only be used once.' : mode === 'login' ? 'Log in to pick up where your community left off.' : `Create your ${role.title.toLowerCase()} account to get started.`}</p>
      {!resetMode && <div className="auth-tabs" role="tablist" aria-label="Account action">
        <button type="button" role="tab" aria-selected={mode === 'login'} className={mode === 'login' ? 'active' : ''} onClick={() => { setMode('login'); setError(''); setComplete(null); }}>Log in</button>
        {role.canRegister && <button type="button" role="tab" aria-selected={mode === 'register'} className={mode === 'register' ? 'active' : ''} onClick={() => { setMode('register'); setError(''); setComplete(null); }}>Create account</button>}
      </div>}
      <form className="auth-form" onSubmit={onSubmit}>
        {mode === 'register' && <label htmlFor="auth-name">Full name<input id="auth-name" name="name" type="text" autoComplete="name" minLength="2" maxLength="100" placeholder="Your name" required /></label>}
        {(mode !== 'reset') && <label htmlFor="auth-email">Email address<input id="auth-email" name="email" type="email" autoComplete="email" maxLength="254" placeholder="you@example.com" required /></label>}
        {((mode === 'register' && role.apiRole === 'society_admin') || (mode === 'register' && role.apiRole === 'resident') || (mode === 'login' && role.apiRole !== 'super_admin')) && <label htmlFor="auth-society-id">Society ID{mode === 'login' && <small>Optional if your account has only one approved society.</small>}<input id="auth-society-id" name="society-id" type="number" min="1" placeholder={mode === 'register' ? (role.apiRole === 'society_admin' ? 'Provided by your AptEase contact' : 'Optional') : 'Enter if you belong to multiple societies'} required={mode === 'register' && role.apiRole === 'society_admin'} /></label>}
        {mode === 'reset' && <label htmlFor="auth-reset-token">Reset token<input id="auth-reset-token" name="reset-token" autoComplete="one-time-code" minLength="32" placeholder="Paste the reset token" defaultValue={resetResult?.reset_token || ''} required /></label>}
        {(mode === 'login' || mode === 'register') && <label htmlFor="auth-password">Password<span className="password-wrap"><input id="auth-password" name="password" type={showPassword ? 'text' : 'password'} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} minLength="8" maxLength="128" placeholder="At least 8 characters" required /><button className="show-password" type="button" onClick={() => setShowPassword(!showPassword)} aria-label={showPassword ? 'Hide password' : 'Show password'}>{showPassword ? <EyeOff size={16} /> : <Eye size={16} />}</button></span></label>}
        {mode === 'reset' && <label htmlFor="auth-new-password">New password<span className="password-wrap"><input id="auth-new-password" name="password" type={showPassword ? 'text' : 'password'} autoComplete="new-password" minLength="8" maxLength="128" placeholder="At least 8 characters" required /><button className="show-password" type="button" onClick={() => setShowPassword(!showPassword)} aria-label={showPassword ? 'Hide password' : 'Show password'}>{showPassword ? <EyeOff size={16} /> : <Eye size={16} />}</button></span></label>}
        {error && <p className="auth-error" role="alert">{error}</p>}
        {resetResult && mode === 'forgot' && <div className="auth-security-note" role="status"><KeyRound size={14} /> {resetResult.reset_token ? <>Development reset token: <code>{resetResult.reset_token}</code><button type="button" onClick={() => setMode('reset')}>Enter reset token</button></> : resetResult.message}</div>}
        <button className="button auth-submit" type="submit" disabled={busy}>{busy ? 'Please wait…' : mode === 'forgot' ? 'Get reset token' : mode === 'reset' ? 'Update password' : mode === 'login' ? 'Log in' : 'Create account'} {!busy && <ArrowRight size={16} />}</button>
      </form>
      {mode === 'login' && role.id !== 'super_admin' && <button className="super-admin-secondary-link" type="button" onClick={() => { setMode('forgot'); setError(''); setResetResult(null); }}>Forgot password?</button>}
      <p className="auth-security-note"><ShieldCheck size={14} /> Passwords are hashed with Argon2 by the AptEase API. Refresh tokens remain in an HttpOnly cookie.</p>
    </section>
  </main>;
}
