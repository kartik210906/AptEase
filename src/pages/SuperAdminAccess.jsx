import { Navigate } from 'react-router-dom';

export default function SuperAdminAccess() {
  return <Navigate to="/auth/super_admin" replace />;
}
