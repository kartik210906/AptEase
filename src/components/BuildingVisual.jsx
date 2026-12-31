import { Bell, UsersRound, ShieldCheck, Wrench, CalendarDays } from 'lucide-react';
import { motion } from 'framer-motion';

const orbitItems = [
  { Icon: UsersRound, label: 'Community', className: 'orbit-community', delay: 0.05 },
  { Icon: ShieldCheck, label: 'Security', className: 'orbit-security', delay: 0.18 },
  { Icon: Wrench, label: 'Maintenance', className: 'orbit-maintenance', delay: 0.3 },
  { Icon: CalendarDays, label: 'Visitors', className: 'orbit-visitors', delay: 0.42 },
  { Icon: Bell, label: 'Updates', className: 'orbit-updates', delay: 0.54 },
];

function Tower({ className, floors, delay = 0 }) {
  return <motion.div className={`tower ${className}`} initial={{ opacity: 0, y: 35 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.8, delay, ease: 'easeOut' }}>
    <div className="tower-cap" />
    {Array.from({ length: floors }, (_, i) => <div className="tower-floor" key={i}>
      <span /><span /><span />
    </div>)}
    <div className="tower-base" />
  </motion.div>;
}

export default function BuildingVisual() {
  return <div className="visual-stage" aria-label="Illustration of a modern apartment building surrounded by community services">
    <div className="visual-grid" />
    <div className="visual-glow" />
    <div className="visual-orbit orbit-one" /><div className="visual-orbit orbit-two" />
    <motion.div className="building-scene" initial={{ opacity: 0, scale: 0.94 }} animate={{ opacity: 1, scale: 1 }} transition={{ duration: 1, delay: 0.2 }}>
      <div className="building-halo" />
      <Tower className="tower-left" floors={5} delay={0.35} />
      <Tower className="tower-main" floors={7} delay={0.15} />
      <Tower className="tower-right" floors={6} delay={0.45} />
      <div className="building-plaza"><span /><span /><span /></div>
    </motion.div>
    {orbitItems.map(({ Icon, label, className, delay }) => <motion.div key={label} className={`orbit-chip ${className}`} initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.75 + delay, duration: 0.45 }}>
      <span className="orbit-icon"><Icon size={15} strokeWidth={1.8} /></span><span>{label}</span>
    </motion.div>)}
    <div className="visual-caption"><span className="caption-dot" /> <span>One connected community</span></div>
  </div>;
}
