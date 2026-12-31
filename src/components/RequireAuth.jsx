import { useEffect, useState } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { getCurrentUser, readSession } from '../lib/authApi.js';

const loginPath = { resident: '/auth/resident', society_admin: '/auth/admin', super_admin: '/auth/super_admin' };
const portalPath = { resident: '/resident', society_admin: '/admin', super_admin: '/superadmin' };

export default function RequireAuth({ roles, children }) {
  const location = useLocation();
  const [state, setState] = useState({ loading: true, user: null });

  useEffect(() => {
    let active = true;
    const session = readSession();
    if (!session?.token) {
      setState({ loading: false, user: null });
      return () => { active = false; };
    }
    getCurrentUser(session.token)
      .then(user => { if (active) setState({ loading: false, user }); })
      .catch(() => { if (active) setState({ loading: false, user: null }); });
    return () => { active = false; };
  }, []);

  if (state.loading) return <main className="auth-page" aria-label="Verifying session" />;
  if (!state.user) return <Navigate to={loginPath[roles[0]] || '/auth'} replace state={{ from: location }} />;
  if (!roles.includes(state.user.role)) return <Navigate to={portalPath[state.user.role] || '/auth'} replace />;
  return children;
}
