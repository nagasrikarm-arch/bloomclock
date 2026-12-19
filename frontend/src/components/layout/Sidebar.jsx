import { Boxes, Brain, CalendarDays, Leaf, Sprout, X } from 'lucide-react'
import { BloomMark } from '../common/BotanicalArt.jsx'

const NAV_ITEMS = [
  ['Dashboard', Sprout],
  ['Batch Inventory', Boxes],
  ['Event Planner', CalendarDays],
  ['Recommendations', Leaf],
  ['Memory Centre', Brain],
]
const NAV_LABELS = {
  Dashboard: 'Intelligence Overview',
  'Batch Inventory': 'Batch Data Repository',
  'Event Planner': 'Target Scenarios',
  Recommendations: 'Predictive Intelligence',
  'Memory Centre': 'Experiential Memory',
}

export function Sidebar({ page, batchCount, memoryStatus, mobileNav, onCloseMobile, onNavigate }) {
  return (
    <aside className={`sidebar ${mobileNav ? 'sidebar-open' : ''}`}>
      <div className="brand">
        <span className="brand-mark">
          <BloomMark size={22} />
        </span>
        <span className="brand-wordmark">
          <span className="brand-title">
            bloom<span>clock</span>
          </span>
          <span className="brand-sub">Experiential AI</span>
        </span>
        <button className="mobile-close" onClick={onCloseMobile} aria-label="Close menu">
          <X size={19} />
        </button>
      </div>
      <div className="workspace-label">PREDICTIVE BLOOM DYNAMICS</div>
      <nav>
        {NAV_ITEMS.map(([name, Icon]) => (
          <button
            key={name}
            className={`nav-item ${page === name ? 'nav-active' : ''}`}
            onClick={() => onNavigate(name)}
          >
            <Icon size={17} />
            {NAV_LABELS[name]}
            {name === 'Batch Inventory' && batchCount > 0 && (
              <span className="nav-count">{batchCount}</span>
            )}
          </button>
        ))}
      </nav>
      <div className="sidebar-bottom">
        <div className="season-card">
          <span className="season-icon">
            <Leaf size={16} />
          </span>
          <div>
            <strong>Learn from recorded outcomes</strong>
            <small>Retain · Recall · Reflect · Learn</small>
          </div>
        </div>
        <div className="profile">
          <span className="profile-avatar">B</span>
          <div>
            <strong>BloomClock AI</strong>
            <small>AI memory platform</small>
          </div>
          <span
            className={`online-dot ${memoryStatus?.status === 'connected' ? 'is-online' : ''}`}
            title={`Hindsight ${memoryStatus?.status || 'status unknown'}`}
            aria-label={`Hindsight ${memoryStatus?.status || 'status unknown'}`}
          />
        </div>
      </div>
    </aside>
  )
}
