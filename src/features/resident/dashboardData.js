export const residentDashboardData = {
  user: { name: 'Rahul Sharma', accountType: 'Flat owner', society: 'Greenview Residency', flat: 'A-302', tower: 'Tower A' },
  maintenance: { due: 4250, status: 'Due soon', dayOfMonth: 10 },
  complaints: { inProgress: 1, awaitingYou: 0, resolvedThisMonth: 2, latest: { id: 'AE-2048', title: 'Bathroom ceiling pipe leakage', status: 'In progress', updated: 'Updated today' } },
  visitor: { name: 'Meera Sharma', relation: 'Family', schedule: 'Tomorrow · 4:30 PM', pass: '•• 4821' },
  announcements: [
    { id: 'notice-1', category: 'Society update', title: 'Water tank cleaning on Saturday', detail: 'Supply may be interrupted between 10:00 AM and 1:00 PM.', date: 'Today', pinned: true },
    { id: 'notice-2', category: 'Community', title: 'Lobby reading corner is open', detail: 'Drop by the ground floor lounge and explore the new collection.', date: 'Yesterday', pinned: false },
  ],
  booking: { facility: 'Sky lounge', time: 'Today · 6:30–7:30 PM', status: 'Confirmed' },
  event: { name: 'Courtyard supper club', time: 'Friday · 7:00 PM', location: 'Garden terrace', going: 'RSVPs open' },
  suggestion: { title: 'Plan around the water maintenance', detail: 'The society notice mentions a Saturday interruption. You may want to fill your water containers beforehand.' },
};
