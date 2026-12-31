export const planModules = {
  complaints: 'Complaint Management',
  visitors: 'Visitor Management',
  announcements: 'Announcements',
  documents: 'Document Centre',
  dashboard: 'Basic Society Dashboard',
  maintenance: 'Maintenance & Payments',
  amenities: 'Amenity Booking',
  community: 'Community Hub',
  ai: 'AptEase AI',
  reports: 'Advanced Reports',
  analytics: 'Advanced Analytics',
  enhancedAi: 'Enhanced AI Capabilities',
  prioritySupport: 'Priority Support',
  custom: 'Custom Configurations',
  administration: 'Advanced Administration',
};

export const plans = [
  {
    id: 'free', name: 'AptEase Free', priceLabel: '₹0', cadence: '/ month', badge: 'Free Forever',
    description: 'A genuinely useful starting point for complaint resolution.',
    modules: ['complaints'],
  },
  {
    id: 'basic', name: 'AptEase Basic', priceLabel: 'Pricing to be announced', cadence: '',
    description: 'The essentials for staying connected with residents.',
    modules: ['complaints', 'visitors', 'announcements', 'documents', 'dashboard'],
  },
  {
    id: 'professional', name: 'AptEase Professional', priceLabel: 'Pricing to be announced', cadence: '', badge: 'Recommended',
    description: 'A complete toolkit for managing everyday community life.',
    modules: ['complaints', 'visitors', 'announcements', 'documents', 'dashboard', 'maintenance', 'amenities', 'community', 'ai', 'reports'],
  },
  {
    id: 'enterprise', name: 'AptEase Enterprise', priceLabel: 'Contact for pricing', cadence: '',
    description: 'Additional support and configuration for larger communities.',
    modules: ['complaints', 'visitors', 'announcements', 'documents', 'dashboard', 'maintenance', 'amenities', 'community', 'ai', 'reports', 'analytics', 'enhancedAi', 'prioritySupport', 'custom', 'administration'],
  },
];

export const planById = id => plans.find(plan => plan.id === id) || plans[0];
export const moduleRows = Object.entries(planModules).map(([id, label]) => ({ id, label }));
