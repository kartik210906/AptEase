import { useMemo, useState } from 'react';
import { Link, NavLink } from 'react-router-dom';
import { ArrowLeft, Bell, CalendarDays, Check, ChevronRight, CircleHelp, Clock3, Dumbbell, FileText, Home, LogOut, Plus, ShieldCheck, Sparkles, UsersRound, Wallet, X } from 'lucide-react';
import BrandMark from '../components/BrandMark.jsx';
import '../resident-dashboard-refinement.css';
import { residentDashboardData as data } from '../features/resident/dashboardData.js';
import { useResidentState } from '../features/resident/useResidentState.js';

const STORAGE_KEY = 'aptease.resident.amenities.v1';
const facilities = [
  { id: 'sky-lounge', name: 'Sky lounge', type: 'Shared space', capacity: 'Up to 12 guests', hours: '8:00 AM – 10:00 PM' },
  { id: 'fitness-studio', name: 'Fitness studio', type: 'Wellness', capacity: 'Up to 8 residents', hours: '6:00 AM – 10:00 PM' },
  { id: 'court', name: 'Badminton court', type: 'Sports', capacity: '2–4 residents', hours: '6:00 AM – 9:00 PM' },
  { id: 'party-hall', name: 'Community hall', type: 'Event space', capacity: 'Up to 40 guests', hours: '9:00 AM – 10:00 PM' },
];
const slots = ['9:00 AM – 10:00 AM', '11:00 AM – 12:00 PM', '2:00 PM – 3:00 PM', '4:30 PM – 5:30 PM', '6:30 PM – 7:30 PM'];
const today = () => new Date().toISOString().slice(0, 10);
function readBookings() {
  try { const saved = JSON.parse(localStorage.getItem(STORAGE_KEY)); if (Array.isArray(saved)) return saved; } catch { /* Use the current demo reservation. */ }
  return [{ id: 'BK-5802', facility: data.booking.facility, date: today(), slot: '6:30 PM – 7:30 PM', status: 'Confirmed', purpose: 'Evening gathering' }];
}

export default function ResidentAmenities() {
  const [bookings, setBookings, apiStatus] = useResidentState('amenities', STORAGE_KEY, readBookings);
  const [facilityId, setFacilityId] = useState(facilities[0].id);
  const [date, setDate] = useState(today());
  const [slot, setSlot] = useState('');
  const [purpose, setPurpose] = useState('');
  const [filter, setFilter] = useState('Upcoming');
  const [notice, setNotice] = useState('');
  const currentFacility = facilities.find(facility => facility.id === facilityId);
  const visibleBookings = useMemo(() => bookings.filter(booking => filter === 'All' || booking.status === 'Confirmed'), [bookings, filter]);
  function persist(next) { setBookings(next); try { localStorage.setItem(STORAGE_KEY, JSON.stringify(next)); } catch { /* Keep this session usable if storage is blocked. */ } }
  function book(event) {
    event.preventDefault();
    const reservation = { id: `BK-${String(Date.now()).slice(-4)}`, facility: currentFacility.name, date, slot, status: 'Confirmed', purpose: purpose.trim() || 'Personal use' };
    persist([reservation, ...bookings]); setNotice(`${currentFacility.name} reserved for ${slot}.`); setSlot(''); setPurpose('');
  }
  function cancel(id) { persist(bookings.filter(booking => booking.id !== id)); setNotice('Booking cancelled.'); }
  function dateLabel(value) { return new Date(`${value}T12:00:00`).toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' }); }
  const Icon = facility => facility.id === 'fitness-studio' ? Dumbbell : facility.id === 'party-hall' ? UsersRound : CalendarDays;

  return <div className="resident-shell complaint-route-shell">
        <aside className="resident-sidebar"><Link to="/" className="wordmark resident-brand"><BrandMark size={30} /><span>Apt<span>Ease</span></span></Link><div className="resident-society"><span className="society-avatar"><Home size={15} /></span><span><strong>{data.user.society}</strong><small>{data.user.tower} · {data.user.flat}</small></span></div><div className="resident-nav-label">YOUR HOME</div><nav className="resident-nav" aria-label="Resident portal modules"><NavLink end to="/resident" className={({ isActive }) => `resident-nav-item ${isActive ? 'active' : ''}`}><Home size={16} /><span>Dashboard</span></NavLink>{[['Complaints', FileText, '/resident/complaints'], ['Visitors', ShieldCheck, '/resident/visitors'], ['Maintenance', Wallet, '/resident/maintenance'], ['Amenities', CalendarDays, '/resident/amenities'], ['Community', UsersRound, '/resident/community'], ['AptEase AI', Sparkles, '/resident/ai'], ['Documents', FileText, '/resident/documents']].map(([label, IconComponent, href]) => ['Complaints', 'Visitors', 'Maintenance', 'Amenities', 'Community', 'AptEase AI', 'Documents'].includes(label) ? <NavLink key={label} to={href} className={({ isActive }) => `resident-nav-item ${isActive ? 'active' : ''}`}><IconComponent size={16} /><span>{label}</span></NavLink> : <a className="resident-nav-item planned" key={label} href={href} aria-disabled="true"><IconComponent size={16} /><span>{label}</span><span className="planned-dot" /></a>)}</nav><div className="resident-sidebar-bottom"><div className="resident-help"><CircleHelp size={16} /><span>Need a hand?<small>Community support</small></span><ChevronRight size={14} /></div><Link to="/" className="resident-signout"><LogOut size={15} /> Back to AptEase</Link></div></aside>
    <main className="resident-main"><header className="resident-topbar"><div><span className="portal-kicker">RESIDENT PORTAL <span className="demo-pill">{apiStatus === 'connected' ? 'API CONNECTED' : apiStatus === 'offline' ? 'LOCAL CACHE' : 'CONNECTING'}</span></span><p>{data.user.society} <span>·</span> {data.user.tower} / {data.user.flat}</p></div><div className="resident-top-actions"><button className="resident-icon-button" aria-label="Notifications"><Bell size={17} /></button><div className="resident-profile"><span className="resident-avatar">RS</span><span><strong>{data.user.name}</strong><small>{data.user.accountType}</small></span></div></div></header>
      <div className="resident-content complaint-content"><Link className="complaint-back-link" to="/resident"><ArrowLeft size={14} /> Resident dashboard</Link><section className="complaint-page-heading"><div><span className="resident-date">RESIDENT SERVICES</span><h1>Amenity booking</h1><p>Find a space, choose a time, and manage your society reservations.</p></div></section>
        <div className="amenity-layout"><section className="amenity-catalog"><div className="amenity-section-heading"><div><span className="resident-date">SOCIETY FACILITIES</span><h2>Available amenities</h2></div><span>{facilities.length} facilities</span></div><div className="amenity-facility-list">{facilities.map(facility => { const FacilityIcon = Icon(facility); return <button type="button" key={facility.id} className={`amenity-facility-row ${facilityId === facility.id ? 'selected' : ''}`} onClick={() => { setFacilityId(facility.id); setSlot(''); }}><span className="amenity-facility-icon"><FacilityIcon size={17} /></span><span className="amenity-facility-copy"><strong>{facility.name}</strong><small>{facility.type} · {facility.capacity}</small></span><span className="amenity-hours">{facility.hours}</span><ChevronRight size={15} /></button>; })}</div><div className="amenity-bookings"><div className="amenity-section-heading"><div><span className="resident-date">YOUR RESERVATIONS</span><h2>Bookings</h2></div><div className="complaint-filter-row" role="group" aria-label="Filter bookings">{['Upcoming', 'All'].map(item => <button key={item} type="button" className={filter === item ? 'active' : ''} onClick={() => setFilter(item)}>{item}</button>)}</div></div>{visibleBookings.length ? visibleBookings.map(booking => <article className="amenity-booking-row" key={booking.id}><span className="amenity-booking-mark"><CalendarDays size={15} /></span><div><strong>{booking.facility}</strong><small>{dateLabel(booking.date)} · {booking.slot}</small></div><span className="complaint-state state-resolved">{booking.status}</span><button type="button" className="amenity-cancel" onClick={() => cancel(booking.id)} aria-label={`Cancel ${booking.facility} booking`}><X size={15} /></button></article>) : <p className="complaint-empty">No upcoming bookings. Choose a facility to reserve a time.</p>}</div></section>
          <section className="amenity-booking-panel"><div className="complaint-detail-heading"><div><span className="resident-date">MAKE A RESERVATION</span><h2>{currentFacility.name}</h2><p>{currentFacility.type} · {currentFacility.capacity}</p></div><span className="amenity-selected-icon"><CalendarDays size={18} /></span></div><form className="complaint-form" onSubmit={book}><label>Booking date<input type="date" required min={today()} value={date} onChange={event => setDate(event.target.value)} /></label><fieldset className="amenity-slot-field"><legend>Available time slots</legend><div>{slots.map(item => <button key={item} type="button" className={`amenity-slot ${slot === item ? 'selected' : ''}`} onClick={() => setSlot(item)}>{item}</button>)}</div></fieldset><label>Booking note <span className="amenity-optional">Optional</span><input maxLength={100} value={purpose} onChange={event => setPurpose(event.target.value)} placeholder="Add a short note" /></label><button type="submit" className="resident-primary-action amenity-submit" disabled={!slot}><Plus size={15} /> Confirm booking</button><p className="complaint-local-note">Reservations are stored locally in this browser demo. Please follow society facility guidelines.</p></form></section></div>
        {notice && <div className="maintenance-receipt-notice" role="status"><Check size={15} />{notice}</div>}
        <footer className="resident-page-footer"><span>Facility availability is illustrative demo data.</span><span>AptEase · Connected living</span></footer>
      </div>
    </main>
  </div>;
}
