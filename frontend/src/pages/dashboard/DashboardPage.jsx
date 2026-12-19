import { Brain, CalendarDays, Clock3, Flower2, Plus } from 'lucide-react'
import { PageHeading } from '../../components/layout/PageHeading.jsx'
import { LoadState } from '../../components/common/Feedback.jsx'
import { MetricCard } from '../../components/common/MetricCard.jsx'
import { LivingBloomClock } from '../../components/common/LivingBloomClock.jsx'
import { getLocalToday } from '../../utils/dates.js'
import { EventTimeline } from './EventTimeline.jsx'
import { RecentMemoryPanel } from './RecentMemoryPanel.jsx'
import { InventoryPreview } from './InventoryPreview.jsx'
import { SpotlightEvent } from './SpotlightEvent.jsx'

export function DashboardPage({
  batches,
  events,
  memoryStatus,
  memoryActivity,
  memoryActivityError,
  loading,
  error,
  onRefresh,
  onNavigate,
}) {
  const today = getLocalToday()
  const upcoming = events
    .filter((e) => e.event_date >= today)
    .sort((a, b) => a.event_date.localeCompare(b.event_date))
  const recentOutcomes = memoryActivityError
    ? '—'
    : memoryActivity.filter((item) => item.kind === 'outcome').length
  const showState = loading || error

  return (
    <>
      <PageHeading
        eyebrow="EXPERIENTIAL INTELLIGENCE · PREDICTIVE BLOOM DYNAMICS"
        title="Agent Intelligence Overview"
        description="Monitor batch lifecycle observations, prediction activity, and the historical evidence available for decision support."
        action={
          <button className="button button-primary" onClick={() => onNavigate('Batch Inventory')}>
            <Plus size={16} /> Add batch record
          </button>
        }
      />
      {showState ? (
        <LoadState loading={loading} error={error} onRetry={onRefresh} />
      ) : (
        <>
          <div className="metric-grid">
            <MetricCard
              icon={Flower2}
              label="Active batch records"
              value={batches.length}
              note="Structured analytical inputs"
            />
            <MetricCard
              icon={CalendarDays}
              label="Active target scenarios"
              value={upcoming.length}
              note="Defined target dates"
              tone="blush"
            />
            <MetricCard
              icon={Clock3}
              label="Recent recorded outcomes"
              value={recentOutcomes}
              note={
                memoryActivityError
                  ? 'Recent activity could not be loaded'
                  : `Among ${memoryActivity.length} latest local activity records`
              }
              tone="sand"
            />
            <MetricCard
              icon={Brain}
              label="Retained experiences"
              value="Not reported"
              note="Hindsight does not expose a total"
            />
          </div>
          <div className="bento-grid">
            <LivingBloomClock batches={batches} upcoming={upcoming} onNavigate={onNavigate} />
            <div className="bento-side">
              <EventTimeline upcoming={upcoming} onNavigate={onNavigate} />
              <RecentMemoryPanel
                memoryStatus={memoryStatus}
                memoryActivity={memoryActivity}
                memoryActivityError={memoryActivityError}
                onNavigate={onNavigate}
              />
            </div>
          </div>
          <div className="bento-bottom">
            <InventoryPreview batches={batches} onNavigate={onNavigate} />
            <SpotlightEvent event={upcoming[0]} onNavigate={onNavigate} />
          </div>
        </>
      )}
    </>
  )
}
