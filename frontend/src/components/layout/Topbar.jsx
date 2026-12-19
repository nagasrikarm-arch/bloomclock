import { CalendarDays, ChevronRight, Menu } from 'lucide-react'
import { dateLabel, getLocalToday } from '../../utils/dates.js'

const PAGE_LABELS = {
  Dashboard: 'Intelligence Overview',
  'Batch Inventory': 'Batch Data Repository',
  'Event Planner': 'Target Scenarios',
  Recommendations: 'Predictive Intelligence',
  'Memory Centre': 'Experiential Memory',
}

export function Topbar({ page, onOpenMobile, user, onLogout }) {
  const today = getLocalToday()
  return (
    <header className="topbar">
      <button className="mobile-menu" onClick={onOpenMobile} aria-label="Open menu">
        <Menu size={20} />
      </button>
      <div className="breadcrumb">
        BloomClock <ChevronRight size={14} /> <strong>{PAGE_LABELS[page] || page}</strong>
      </div>
      <div className="topbar-right">
        <span className="today-label">
          <CalendarDays size={15} />
          {dateLabel(today, { weekday: 'short', month: 'short', day: 'numeric' })}
        </span>
        {user && <button className="account-logout" onClick={onLogout} title={user.email}>Log out</button>}
        <span className="top-avatar">{user?.email?.[0]?.toUpperCase() || 'B'}</span>
      </div>
    </header>
  )
}
