import { Navigate, Route, Routes } from 'react-router-dom';
import LandingPage from './pages/LandingPage.jsx';
import PortalPreview from './pages/PortalPreview.jsx';
import AuthPage from './pages/AuthPage.jsx';
import ResidentDashboard from './pages/ResidentDashboard.jsx';
import ResidentComplaints from './pages/ResidentComplaints.jsx';
import AdminComplaints from './pages/AdminComplaints.jsx';
import AdminVisitors from './pages/AdminVisitors.jsx';
import ResidentVisitors from './pages/ResidentVisitors.jsx';
import ResidentMaintenance from './pages/ResidentMaintenance.jsx';
import ResidentAmenities from './pages/ResidentAmenities.jsx';
import ResidentCommunity from './pages/ResidentCommunity.jsx';
import ResidentAI from './pages/ResidentAI.jsx';
import ResidentDocuments from './pages/ResidentDocuments.jsx';
import { portalPreviews } from './features/portals/portalRoutes.js';
import RegistrationLayout from './features/societyRegistration/components/RegistrationLayout.jsx';
import SocietyInformation from './features/societyRegistration/pages/SocietyInformation.jsx';
import PrimaryContact from './features/societyRegistration/pages/PrimaryContact.jsx';
import ApartmentStructure from './features/societyRegistration/pages/ApartmentStructure.jsx';
import FacilitiesConfiguration from './features/societyRegistration/pages/FacilitiesConfiguration.jsx';
import SubscriptionSelection from './features/societyRegistration/pages/SubscriptionSelection.jsx';
import RegistrationReview from './features/societyRegistration/pages/RegistrationReview.jsx';
import RegistrationSubmitted from './features/societyRegistration/pages/RegistrationSubmitted.jsx';
import ApplicationStatus from './features/societyRegistration/pages/ApplicationStatus.jsx';
import ApplicationList from './features/societyRegistration/pages/ApplicationList.jsx';
import ApplicationDetails from './features/societyRegistration/pages/ApplicationDetails.jsx';
import RequireAuth from './components/RequireAuth.jsx';

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/auth" element={<AuthPage />} />
      <Route path="/auth/:role" element={<AuthPage />} />
      <Route path="/resident" element={<RequireAuth roles={['resident']}><ResidentDashboard /></RequireAuth>} />
      <Route path="/resident/complaints" element={<RequireAuth roles={['resident']}><ResidentComplaints /></RequireAuth>} />
      <Route path="/admin/complaints" element={<RequireAuth roles={['society_admin', 'super_admin']}><AdminComplaints /></RequireAuth>} />
      <Route path="/admin/visitors" element={<RequireAuth roles={['society_admin']}><AdminVisitors /></RequireAuth>} />
      <Route path="/resident/visitors" element={<RequireAuth roles={['resident']}><ResidentVisitors /></RequireAuth>} />
      <Route path="/resident/maintenance" element={<RequireAuth roles={['resident']}><ResidentMaintenance /></RequireAuth>} />
      <Route path="/resident/amenities" element={<RequireAuth roles={['resident']}><ResidentAmenities /></RequireAuth>} />
      <Route path="/resident/community" element={<RequireAuth roles={['resident']}><ResidentCommunity /></RequireAuth>} />
      <Route path="/resident/ai" element={<RequireAuth roles={['resident']}><ResidentAI /></RequireAuth>} />
      <Route path="/resident/documents" element={<RequireAuth roles={['resident']}><ResidentDocuments /></RequireAuth>} />
      <Route path="/register-society" element={<RegistrationLayout />}>
        <Route index element={<SocietyInformation />} />
        <Route path="contact" element={<PrimaryContact />} />
        <Route path="structure" element={<ApartmentStructure />} />
        <Route path="facilities" element={<FacilitiesConfiguration />} />
        <Route path="plan" element={<SubscriptionSelection />} />
        <Route path="review" element={<RegistrationReview />} />
      </Route>
      <Route path="/application-submitted" element={<RegistrationSubmitted />} />
      <Route path="/application-status" element={<ApplicationStatus />} />
      <Route path="/super-admin/access" element={<Navigate to="/auth/super_admin" replace />} />
      <Route path="/superadmin" element={<RequireAuth roles={['super_admin']}><PortalPreview role="AptEase Super Admin" /></RequireAuth>} />
      <Route path="/super-admin/applications" element={<RequireAuth roles={['super_admin']}><ApplicationList /></RequireAuth>} />
      <Route path="/super-admin/applications/:applicationId" element={<RequireAuth roles={['super_admin']}><ApplicationDetails /></RequireAuth>} />
      {portalPreviews.filter(({ path }) => path === '/admin').map(({ path, role }) => <Route key={path} path={path} element={<RequireAuth roles={['society_admin']}><PortalPreview role={role} /></RequireAuth>} />)}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
