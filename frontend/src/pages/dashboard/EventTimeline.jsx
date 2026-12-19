import { ArrowRight } from 'lucide-react'
import { PanelTitle } from '../../components/common/PanelTitle.jsx'
import { DemoTag, EmptyInline } from '../../components/common/Feedback.jsx'
import { dateLabel, daysUntil } from '../../utils/dates.js'

export function EventTimeline({ upcoming, onNavigate }) {
  return (
    <section className="panel timeline-panel">
      <PanelTitle
        eyebrow="ACTIVE TARGET SCENARIOS"
        title="Target dates"
        action={
          <button className="text-link" onClick={() => onNavigate('Event Planner')}>
            View all <ArrowRight size={14} />
          </button>
        }
      />
      {upcoming.length ? (
        <div className="event-timeline">
          {upcoming.slice(0, 5).map((event, index) => (
            <div className="timeline-item" key={event.id}>
              <div className="timeline-date">
                <strong>
                  {dateLabel(event.event_date, { month: 'short', day: '2-digit' })
                    .split(' ')[1]
                    ?.replace(',', '')}
                </strong>
                <span>{dateLabel(event.event_date, { month: 'short' }).toUpperCase()}</span>
              </div>
              <div className="timeline-rail">
                <span className={`timeline-dot ${index === 0 ? 'dot-current' : ''}`} />
                {index < Math.min(upcoming.length, 5) - 1 && <i />}
              </div>
              <div className="timeline-copy">
                <strong>
                  {event.name}
                  {event.is_synthetic && <DemoTag />}
                </strong>
                <span>
                  {event.flower_name || 'Any variety'} · {event.stem_count} stems ·{' '}
                  {event.desired_stage}
                </span>
              </div>
              <span className="days-away">{daysUntil(event.event_date)}</span>
            </div>
          ))}
        </div>
      ) : (
        <EmptyInline
          title="No target scenarios yet"
          copy="Define a target date, required bloom stage, and quantity to evaluate batch readiness."
          action={
            <button className="text-link" onClick={() => onNavigate('Event Planner')}>
              Define a target scenario <ArrowRight size={14} />
            </button>
          }
        />
      )}
    </section>
  )
}
